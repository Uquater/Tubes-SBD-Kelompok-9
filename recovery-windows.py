"""Uji PITR pada instans praktikum Windows dan instans pemulihan terpisah."""

import configparser
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import time
from contextlib import closing
from tempfile import TemporaryDirectory

import pymysql

from koneksi import connect


def state(cursor):
    results = {}
    for name in ("pesanan", "detail_pesanan", "produk", "pelanggan"):
        cursor.execute(f"SELECT COUNT(*) FROM {name}")
        count = cursor.fetchone()[0]
        cursor.execute(f"CHECKSUM TABLE {name}")
        results[name] = [count, cursor.fetchone()[1]]
    return results


def position(cursor):
    cursor.execute("SHOW BINARY LOG STATUS")
    return cursor.fetchone()[:2]


def run(command, **options):
    return subprocess.run(command, check=True, **options)


def recover():
    client = Path(os.environ["NIAGA_MYSQL_FILE"]).resolve()
    lab = client.parent
    windows = lab.parent
    base = windows / "alat" / "mysql-8.4.7-winx64"
    source = configparser.ConfigParser(interpolation=None)
    source.read(client, encoding="utf-8")
    password = source["client"]["password"]
    if not re.fullmatch(r"[A-F0-9]{64}", password):
        raise RuntimeError("Konfigurasi praktikum Windows tidak sesuai.")
    port = 13307
    for checked_port in (18409, port):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", checked_port)) == 0:
                raise RuntimeError(f"Kosongkan port {checked_port} sebelum uji PITR.")

    proof = windows / "hasil" / time.strftime("pitr_%Y%m%d_%H%M%S")
    proof.mkdir()
    archive = lab / "salinan" / "binlog"
    archive.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="pitr_", dir=lab) as scratch_name:
        scratch = Path(scratch_name)
        instance = scratch / "instance"
        auth_file = scratch / "client.ini"
        auth_file.write_text(
            f"[client]\nhost=127.0.0.1\nport={port}\nprotocol=tcp\nuser=root\npassword={password}\n",
            encoding="ascii",
        )
        init = scratch / "init.sql"
        init.write_text(f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{password}';\n", encoding="ascii")
        options = [
            str(base / "bin/mysqld.exe"), "--no-defaults",
            f"--basedir={base}", f"--datadir={instance}", f"--log-error={proof / 'mysql-pulih.log'}",
        ]
        run(options + ["--initialize-insecure"])
        server = subprocess.Popen(
            options + ["--bind-address=127.0.0.1", f"--port={port}", "--mysqlx=OFF",
                       "--innodb-buffer-pool-size=256M", f"--init-file={init}"],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        target_args = {"host": "127.0.0.1", "port": port, "user": "root", "password": password}
        try:
            for _ in range(60):
                if server.poll() is not None:
                    raise RuntimeError("Server pemulihan berhenti sebelum siap.")
                try:
                    target = pymysql.connect(**target_args, autocommit=True)
                    break
                except pymysql.OperationalError:
                    time.sleep(0.5)
            else:
                raise RuntimeError("Server pemulihan belum siap.")
            init.unlink()
            with closing(target), closing(connect(user="root", database="db_ecommerce", autocommit=True, lab_only=True)) as primary:
                main = primary.cursor()
                main.execute("SELECT @@log_bin, @@binlog_format")
                if main.fetchone() != (1, "ROW"):
                    raise RuntimeError("PITR memerlukan binary log ROW.")
                main.execute("SELECT COUNT(*) FROM pelanggan WHERE email='pitr@demo.test'")
                if main.fetchone()[0]:
                    raise RuntimeError("Penanda PITR masih ada. Tinjau uji sebelumnya.")
                main.execute("FLUSH BINARY LOGS")
                backup_start = time.monotonic()
                result = run(
                    [os.environ.get("NIAGA_POWERSHELL", "powershell.exe"),
                     "-NoProfile", "-File", "backup-windows.ps1", "Full"],
                    capture_output=True, text=True,
                )
                backup = time.monotonic() - backup_start
                dump = Path(result.stdout.strip().splitlines()[-1])
                log, begin = position(main)
                with dump.open("rb") as stream:
                    header = stream.read(8192)
                if f"SOURCE_LOG_FILE='{log}', SOURCE_LOG_POS={begin}".encode() not in header:
                    raise RuntimeError("Koordinat snapshot berubah. Ulangi tanpa penulisan aplikasi.")
                main.execute(
                    "INSERT INTO pelanggan(nama_lengkap,email,kota,tanggal_daftar) "
                    "VALUES ('Penanda PITR','pitr@demo.test','Surabaya',CURDATE())"
                )
                marker = main.lastrowid
                before = state(main)
                active, end = position(main)
                if active != log:
                    raise RuntimeError("Binlog beralih selama simulasi.")
                main.execute("SELECT NOW(6)")
                incident_time = str(main.fetchone()[0])
                main.execute(
                    "DELETE FROM pelanggan WHERE pelanggan_id=%s AND email='pitr@demo.test'", (marker,)
                )
                assert main.rowcount == 1
                main.execute("SELECT COUNT(*) FROM pelanggan WHERE pelanggan_id=%s", (marker,))
                assert main.fetchone()[0] == 0
                main.execute("FLUSH BINARY LOGS")
                archived = archive / log
                shutil.copy2(lab / "instance" / log, archived)
                mysql = [str(base / "bin/mysql.exe"), f"--defaults-file={auth_file}"]
                restore_start = time.monotonic()
                with dump.open("rb") as stream:
                    run(mysql, stdin=stream)
                restore = time.monotonic() - restore_start
                replay = scratch / "replay.sql"
                with replay.open("wb") as stream:
                    run([str(base / "bin/mysqlbinlog.exe"), "--no-defaults",
                         f"--start-position={begin}", f"--stop-position={end}", str(archived)], stdout=stream)
                with replay.open("rb") as stream:
                    run(mysql, stdin=stream)
                restored = target.cursor()
                restored.execute("USE db_ecommerce")
                after = state(restored)
                restored.execute("SELECT COUNT(*) FROM pelanggan WHERE pelanggan_id=%s", (marker,))
                assert restored.fetchone()[0] == 1 and before == after
                report = {
                    "dump_bytes": dump.stat().st_size, "backup_seconds": backup,
                    "restore_seconds": restore, "pitr_and_check_seconds": time.monotonic() - restore_start,
                    "position": [log, begin, end], "incident_time": incident_time, "marker": marker,
                    "marker_on_primary": 0, "marker_on_recovery": 1, "before": before, "after": after,
                }
                output = json.dumps(report, indent=2)
                (proof / "recovery.json").write_text(output, encoding="utf-8")
                print(output)
        finally:
            if server.poll() is None:
                subprocess.run([str(base / "bin/mysqladmin.exe"), f"--defaults-file={auth_file}", "shutdown"], check=False)
                try:
                    server.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    server.terminate()
                    server.wait(timeout=10)


if __name__ == "__main__":
    recover()

"""Windows launcher for an existing Niaga installation. No database initialization."""
from pathlib import Path
import os, sys, socket, subprocess, time, configparser, urllib.request, threading
from contextlib import closing

ROOT = Path(__file__).resolve().parent
WIN = ROOT.parent / "Windows"
LAB = WIN / "privat"
MYSQL = WIN / "alat/mysql-8.4.7-winx64"
CLIENT = LAB / "mysql-client.ini"
URL = "http://127.0.0.1:18409/"
STOP = LAB / "niaga.stop"
READY = LAB / "niaga.ready"
os.chdir(ROOT)
os.environ["NIAGA_MYSQL_FILE"] = str(CLIENT)


def listening(port):
    with socket.socket() as s:
        s.settimeout(.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def check_files():
    for p in (CLIENT, LAB/"local.json", LAB/"instance/auto.cnf", MYSQL/"bin/mysqld.exe",
              MYSQL/"bin/mysql.exe", ROOT/"app.py", ROOT/"index.html"):
        if not p.is_file():
            raise RuntimeError(f"Belum siap: {p}. Periksa instalasi Niaga. Jangan ulangi Init pada data lama.")
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(CLIENT)
    if cfg.getint("client", "port") != 13306 or cfg.get("client","host") != "127.0.0.1":
        raise RuntimeError("Konfigurasi bukan MySQL praktikum 127.0.0.1:13306.")


def database(start):
    from koneksi import connect
    if not listening(13306):
        if not start:
            raise RuntimeError("MySQL belum aktif. Klik 2_JALANKAN_NIAGA terlebih dahulu.")
        print("Menyalakan MySQL praktikum ...")
        proc = subprocess.Popen([str(MYSQL/"bin/mysqld.exe"), "--no-defaults",
            f"--basedir={MYSQL}", f"--datadir={LAB/'instance'}", "--bind-address=127.0.0.1",
            "--port=13306", "--mysqlx=OFF", "--local-infile=ON", "--innodb-buffer-pool-size=384M",
            f"--log-error={LAB/'mysql.log'}"], creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(120):
            if proc.poll() is not None:
                raise RuntimeError("MySQL berhenti. Periksa Windows/privat/mysql.log.")
            if listening(13306):
                break
            time.sleep(.5)
    with closing(connect(user="root", lab_only=True, connect_timeout=4, read_timeout=5)) as db:
        with db.cursor() as c:
            c.execute("SELECT 1")
    print("MySQL 13306: instans Niaga terverifikasi.")


def check_web():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(URL, timeout=4) as r:
        if r.url != URL or r.read() != (ROOT/"index.html").read_bytes():
            raise RuntimeError("Port 18409 digunakan aplikasi lain.")


def display():
    check_web()
    print("Niaga siap:", URL)
    if "--no-browser" not in sys.argv:
        try:
            os.startfile(URL)
        except OSError:
            print("Browser tidak terbuka otomatis. Buka alamat di atas secara manual.")


def stop():
    if listening(18409):
        check_web()
        if not READY.is_file():
            raise RuntimeError("Aplikasi dijalankan di luar launcher. Hentikan dengan Ctrl+C di terminal asal.")
        STOP.touch()
        for _ in range(100):
            if not READY.exists() and not listening(18409):
                break
            time.sleep(.2)
        else:
            raise RuntimeError("Aplikasi belum berhenti. MySQL tetap aktif.")
    if listening(13306):
        database(False)
        subprocess.run([str(MYSQL/"bin/mysqladmin.exe"), f"--defaults-file={CLIENT}", "shutdown"],
                       check=True, timeout=60)
    print("Niaga dan MySQL praktikum berhenti.")


def main(action):
    check_files()
    if action == "stop":
        return stop()
    if action == "start" and listening(18409):
        check_web()
    database(action in ("start", "sql"))
    if action == "sql":
        return subprocess.call([str(MYSQL/"bin/mysql.exe"), f"--defaults-file={CLIENT}", "db_ecommerce"])
    import app
    with closing(app.connect()) as db:
        with db.cursor() as c:
            c.execute("SELECT pesanan_id FROM pesanan WHERE status_pesanan='PAID' AND tanggal_pesanan>='2025-12-01' AND tanggal_pesanan<'2026-01-01' LIMIT 1")
            if not c.fetchone():
                raise RuntimeError("Pesanan PAID Desember 2025 tidak ditemukan.")
    print("Database dan filter demo PAID: OK.")
    if action == "check":
        check_web()
        print("Halaman web: OK.")
        return
    if listening(18409):
        return display()
    from waitress import create_server
    server = create_server(app.app, host="127.0.0.1", port=18409, threads=8)
    worker = threading.Thread(target=server.run, daemon=True)
    worker.start()
    try:
        STOP.unlink(missing_ok=True)
        check_web()
        READY.touch()
        display()
        print("Biarkan jendela ini terbuka. Selesai demo, klik 4_HENTIKAN_NIAGA.")
        while not STOP.exists():
            if not worker.is_alive():
                raise RuntimeError("Server web berhenti.")
            time.sleep(.25)
    finally:
        server.close()
        STOP.unlink(missing_ok=True)
        READY.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1]))
    except KeyboardInterrupt:
        print("Web dihentikan. Klik 4_HENTIKAN_NIAGA untuk mematikan MySQL.")
    except Exception as error:
        print("Gagal:", error)
        sys.exit(1)

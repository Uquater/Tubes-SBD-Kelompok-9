import configparser
import os
from pathlib import Path

import pymysql


def local_config_path():
    lab_file = os.environ.get("NIAGA_MYSQL_FILE")
    return Path(lab_file).with_name("local.json") if lab_file else Path("local.json")


def connect(*, user, password="", lab_only=False, **options):
    lab_file = os.environ.get("NIAGA_MYSQL_FILE")
    if not lab_file:
        return pymysql.connect(
            unix_socket=os.environ["MYSQL_UNIX_PORT"],
            user=user,
            password=password,
            **options,
        )

    config = configparser.ConfigParser(interpolation=None)
    if not config.read(lab_file, encoding="utf-8"):
        raise RuntimeError("Konfigurasi MySQL praktikum tidak ditemukan.")
    client = config["client"]
    lab_path = Path(lab_file).resolve().parent / "instance"
    if client["host"] != "127.0.0.1" or client.getint("port") == 3306:
        raise RuntimeError("Gunakan port khusus MySQL praktikum di localhost.")

    connection = pymysql.connect(
        host=client["host"],
        port=client.getint("port"),
        user=user,
        password=client["password"] if user == "root" else password,
        **options,
    )
    if lab_only:
        with connection.cursor() as cursor:
            cursor.execute("SELECT @@datadir")
            directory = Path(cursor.fetchone()[0]).resolve()
        if directory != lab_path:
            connection.close()
            raise RuntimeError("Direktori data server berbeda dari instans praktikum.")
    return connection

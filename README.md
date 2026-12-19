# Sistem Manajemen Transaksi E-Commerce — Kelompok 9

Aplikasi praktikum lokal. Gunakan direktori kerja kosong di macOS dengan Python 3.12, MySQL Community Server 8.4, Java 17 dan JMeter 5.6.3. Perintah di bawah mengasumsikan peralatan tersebut sudah masuk PATH. Gunakan instans baru yang hanya membuka soket lokal, terpisah dari basis data pribadi. Seluruh data bersifat fiktif. Jalankan dari direktori berisi file ini.

## Persiapan

```sh
umask 077
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
export MYSQL_UNIX_PORT="$PWD/m.sock"
mkdir instance
mysqld --no-defaults --initialize-insecure --datadir="$PWD/instance"
mysqld --no-defaults --skip-networking --mysqlx=OFF --datadir="$PWD/instance" --socket="$MYSQL_UNIX_PORT" --local-infile=ON --daemonize --log-error="$PWD/mysql.log" --pid-file="$PWD/mysql.pid" --innodb-buffer-pool-size=384M --slow-query-log=ON --long-query-time=0.5
python3 generator.py
mysql --no-defaults -S "$MYSQL_UNIX_PORT" -u root < schema.sql
python3 load.py
mysql --no-defaults -S "$MYSQL_UNIX_PORT" -u root < security.sql
python3 setup.py
python3 app.py
```

Jalankan pembuatan skema, generator, pemuatan, dan setup satu kali pada instans baru. Untuk menjalankan ulang aplikasi yang sudah disiapkan, aktifkan lingkungan Python, ekspor MYSQL_UNIX_PORT seperti di atas lalu jalankan app.py. Buka http://127.0.0.1:18409 dan gunakan nama pengguna admin, operator atau manajer dengan kata sandi sesuai entri local.json yang dibuat di mesin sendiri. Simpan file itu secara privat. Login admin untuk menunjukkan pencarian pesanan, klik Detail, lihat Produk, Pelanggan dan Omzet bulanan. Akun uji digunakan JMeter.

## Pengujian

Di terminal kedua pada direktori yang sama, aktifkan lingkungan Python dan ekspor MYSQL_UNIX_PORT. Gunakan berkas pengujian hanya pada aplikasi kelompok di 127.0.0.1. Setiap siklus menambah transaksi fiktif. Untuk melihat bukti dari pengujian laporan, buka halaman index.html pada setiap direktori dashboard di folder hasil.

```sh
umask 077
python3 -c "import json; print('kunci='+json.load(open('local.json'))['uji'])" > test.properties
jmeter -n -t rencana.jmx -q test.properties -Jn=4 -Jseconds=60 -l normal.jtl -e -o normal-html
python3 verify.py
```

Gunakan nama keluaran baru untuk setiap tahap. Pada pengujian bertahap, isi parameter n dan seconds sesuai Tabel 5.4 dengan durasi 120 detik per tahap. Konfigurasi dibatasi ke localhost. Untuk verifikasi hak akses, jalankan verify.py setelah ada minimal satu checkout melalui akun uji. Pengujian memakai data dummy dan mencabut sementara hak UPDATE stok operator sebelum mengembalikannya. Backup manual memakai sh backup.sh dengan variabel MYSQL_UNIX_PORT yang sama. Jadwal otomatis belum diaktifkan. Untuk menghentikan layanan, tekan Ctrl+C pada terminal aplikasi lalu gunakan perintah berikut.

```sh
mysqladmin --no-defaults -S "$MYSQL_UNIX_PORT" -u root shutdown
```

Skrip simulasi pemulihan yang disertakan hanya untuk instans lokal latihan yang dibuat dengan prosedur di atas. Instans pemulihan memerlukan folder pulih baru. Penanda simulasi adalah satu pelanggan fiktif khusus. Jalankan satu kali ketika tidak ada perubahan data lain.

Untuk memeriksa ulang hasil pemulihan gunakan python3 recover.py di direktori praktikum khusus. Skrip menginisialisasi server tambahan dengan jaringan dimatikan, memulihkan data pada soket r.sock, lalu menghentikan server tambahan. Jangan unggah local.json, test.properties, salinan database, kredensial, maupun direktori instance ke repo.

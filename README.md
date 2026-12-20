# Sistem Manajemen Transaksi E-Commerce — Kelompok 9

## Berkas presentasi

[Rilis presentasi Kelompok 9](https://github.com/Uquater/Tubes-SBD-Kelompok-9/releases/tag/presentasi-kelompok-9) memuat kode Windows, video demo, PowerPoint, dan salinan laporan untuk dibaca publik. Dashboard Mac tetap tersedia di folder `hasil`. Uji awal Windows dan bukti pemulihan ada di `hasil-windows`.

## Menjalankan di Windows

Gunakan Windows PowerShell 5.1 bawaan, [Python 3.12 untuk Windows](https://www.python.org/downloads/windows/) dan [MySQL 8.4.7 ZIP untuk Windows x64](https://cdn.mysql.com/archives/mysql-8.4/mysql-8.4.7-winx64.zip). Letakkan checkout atau isi ZIP sumber di `C:\TubesSBD\repo`. Untuk menjalankan JMeter, siapkan Java dan [Apache JMeter 5.6.3 ZIP](https://downloads.apache.org/jmeter/binaries/apache-jmeter-5.6.3.zip). Ekstrak arsip berikut ke folder `Windows\alat`, sejajar dengan checkout.

```text
C:\TubesSBD\Windows\alat\mysql-8.4.7-winx64\bin\mysqld.exe
C:\TubesSBD\Windows\alat\apache-jmeter-5.6.3\bin\jmeter.bat
```

### Cara cepat lewat launcher

- **Laptop baru**. Ekstrak [Kode_Windows.zip](https://github.com/Uquater/Tubes-SBD-Kelompok-9/releases/download/presentasi-kelompok-9/Kode_Windows.zip), siapkan Python dan MySQL sesuai langkah di atas, lalu klik **1_INSTALL_NIAGA.bat** satu kali.
- **Instalasi lama**. Ekstrak [Update_Launcher_Niaga.zip](https://github.com/Uquater/Tubes-SBD-Kelompok-9/releases/download/presentasi-kelompok-9/Update_Launcher_Niaga.zip) di folder repo yang berisi `app.py`.
- Klik **2_JALANKAN_NIAGA.bat** untuk membuka aplikasi. Biarkan terminal launcher terbuka. Klik **5_CEK_KESIAPAN.bat** saat aplikasi berjalan untuk menguji database, filter PAID, dan halaman web. Klik **4_HENTIKAN_NIAGA.bat** setelah aktivitas demo selesai.

[BACA_LAUNCHER.txt](BACA_LAUNCHER.txt) juga menjelaskan cara membuka konsol MySQL praktikum. Perintah PowerShell berikut tersedia untuk menjalankan langkah yang sama secara manual.

```powershell
Set-Location C:\TubesSBD\repo
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell.exe -NoProfile -File .\niaga-windows.ps1 Init
powershell.exe -NoProfile -File .\niaga-windows.ps1 App
```

`Init` hanya untuk instalasi pertama. Skrip membuat instans baru pada 127.0.0.1:13306 dengan data fiktif. Aplikasi berjalan di [localhost:18409](http://127.0.0.1:18409). Sandi akun `admin`, `operator`, `manajer`, dan `uji` ada di `Windows\privat\local.json`. Buka secara pribadi saat menyiapkan demo. Tekan Ctrl+C pada terminal aplikasi untuk menghentikannya dan jalankan `powershell.exe -NoProfile -File .\niaga-windows.ps1 StopDb` untuk menghentikan MySQL secara terpisah. Untuk membuka kembali, jalankan `App`.

Untuk menyalin sandi demo admin di laptop presentasi, jalankan perintah ini dari PowerShell kedua, lalu tempel ke kolom sandi. Siapkan login sebelum memproyeksikan layar.

```powershell
(Get-Content C:\TubesSBD\Windows\privat\local.json -Raw | ConvertFrom-Json).admin | Set-Clipboard
```

Saat aplikasi berjalan, gunakan terminal kedua untuk pengujian.

```powershell
powershell.exe -NoProfile -File .\niaga-windows.ps1 JMeter -Threads 1 -Seconds 12
powershell.exe -NoProfile -File .\niaga-windows.ps1 Verify
```

Rencana JMeter mengarah ke localhost. Uji singkat memeriksa alur dan membuat dashboard di `Windows\hasil`. Setiap checkout menambah pesanan fiktif dan mengurangi stok. `Verify` memerlukan setidaknya satu checkout dari akun uji.

Untuk backup, pemeliharaan, dan pemulihan pada instans praktikum, gunakan perintah berikut.

```powershell
powershell.exe -NoProfile -File .\backup-windows.ps1 Full
powershell.exe -NoProfile -File .\backup-windows.ps1 Arsip
powershell.exe -NoProfile -File .\backup-windows.ps1 Verifikasi
powershell.exe -NoProfile -File .\jadwal-backup-windows.ps1
# Hentikan aplikasi sebelum perintah berikut. MySQL utama tetap berjalan.
powershell.exe -NoProfile -File .\niaga-windows.ps1 Recover
```

PITR memulihkan satu penanda fiktif ke instans kedua pada port 13307. Skrip mencatat pembandingan jumlah baris dan checksum pada `Windows\hasil`. Task Scheduler berjalan dengan akun Windows yang terdaftar saat pengguna login. Arsip binlog dan full backup memerlukan MySQL praktikum aktif. Tiga folder backup mensimulasikan aturan 3-2-1. Lindungi seluruh `Windows\privat` dan simpan hanya bukti yang relevan ke Git.

## Menjalankan di macOS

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

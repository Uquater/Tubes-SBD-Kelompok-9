# Bukti pengujian Niaga di Windows

Pengujian memakai aplikasi dan MySQL milik Kelompok 9 di localhost. Hasil stress test bertahap di [hasil](../hasil) berasal dari sesi Mac.

| Pemeriksaan Windows | Berkas |
| --- | --- |
| Impor 3.000 pelanggan, 3.000 produk, 1.000.000 pesanan dan 1.000.000 detail | [impor.txt](impor.txt) |
| Uji awal JMeter dengan satu thread dan 17 permintaan | [jmeter-konsol.txt](jmeter-konsol.txt), [jmeter-statistics.json](jmeter-statistics.json) |
| Full backup lokal dan hasil eksekusi terjadwal | [backup-windows.txt](backup-windows.txt), [status-jadwal.json](status-jadwal.json) |
| Uji pemulihan pada instans Windows kedua | [recovery.json](recovery.json) |
| Hak akses, REVOKE, login, audit dan CRUD | [verifikasi.txt](verifikasi.txt) |

Bukti tersebut berasal dari sesi Windows yang dipakai dalam laporan. Untuk membuka dashboard HTML Mac, unduh folder terkait lalu buka index.html dari salinan lokal.

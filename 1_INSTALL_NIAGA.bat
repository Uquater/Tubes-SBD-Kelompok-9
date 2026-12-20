@echo off
setlocal
cd /d "%~dp0"
if exist "..\Windows\privat" goto existing
if exist "local.json" goto existing
if not exist "..\Windows\alat\mysql-8.4.7-winx64\bin\mysqld.exe" (
  echo MySQL 8.4.7 ZIP belum diekstrak. Lihat README.md untuk lokasi folder.
  goto failed
)
if not exist ".venv\Scripts\python.exe" (
  if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
    "%LocalAppData%\Programs\Python\Python312\python.exe" -m venv .venv
  ) else (
    py -3.12 -m venv .venv
  )
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Membuat data demo lokal. Tunggu sampai selesai.
powershell.exe -NoProfile -File ".\niaga-windows.ps1" Init
if errorlevel 1 goto failed
echo Instalasi selesai. Klik 2_JALANKAN_NIAGA.
pause
exit /b 0
:existing
echo Konfigurasi sudah ada. Instalasi dibatalkan untuk menjaga data.
echo Gunakan 2_JALANKAN_NIAGA. Jika gagal, periksa instalasi tanpa menghapus data.
pause
exit /b 0
:failed
echo Instalasi belum selesai. Periksa pesan di atas dan README.md.
pause
exit /b 1

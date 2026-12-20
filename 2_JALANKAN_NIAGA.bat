@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Python Niaga belum siap. Baca README.md atau jalankan 1_INSTALL_NIAGA untuk instalasi baru.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -u launcher_niaga.py start %*
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0

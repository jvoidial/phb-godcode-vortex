@echo off
setlocal
set "PYTHONUTF8=1"
where python >nul 2>nul
if errorlevel 1 (
  echo python not found. Install Python 3.10+ and retry. 1>&2
  exit /b 1
)
python "%~dp0phb.py" %*

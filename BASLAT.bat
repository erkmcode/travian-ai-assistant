@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "MODE="
if /i "%~1"=="--ocr-test" set "MODE=--ocr-test"
if /i "%~1"=="--test" set "MODE=--test"
set "EXE=%LocalAppData%\Programs\Python\Python315\python.exe"
if /i "%~1"=="--exe" (
  call "%~dp0PAKETLE.bat"
  if errorlevel 1 exit /b 1
  exit /b 0
)
if /i "%~1"=="--kur" (
  if not exist "%EXE%" exit /b 1
  "%EXE%" -m pip install -r requirements.txt
  if errorlevel 1 exit /b 1
  "%EXE%" -m playwright install chromium
  if errorlevel 1 exit /b 1
  exit /b 0
)
if exist "%EXE%" (
  "%EXE%" -m travian.gui %MODE%
) else (
  where py >nul 2>nul
  if errorlevel 1 (
    python -m travian.gui %MODE%
  ) else (
    py -3 -m travian.gui %MODE%
  )
)
if errorlevel 1 (
  echo Panel acilamadi. Python ve Tkinter kurulumunu kontrol edin.
  pause
  exit /b 1
)

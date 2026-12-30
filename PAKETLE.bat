@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "EXE=%LocalAppData%\Programs\Python\Python315\python.exe"
if not exist "%EXE%" set "EXE=python"
"%EXE%" -m playwright --version || exit /b 1
if not exist ".build-tools\PyInstaller\__main__.py" (
  "%EXE%" -m pip install --target .build-tools pyinstaller==6.22.3 || exit /b 1
)
set "PYTHONPATH=%CD%\.build-tools"
set "PYINSTALLER_CONFIG_DIR=%CD%\build\cache"
set "BROWSERS=%LOCALAPPDATA%\ms-playwright"
"%EXE%" -m PyInstaller --noconfirm --noupx --windowed --onedir --specpath build --name Travian200 ^
  --add-data "%CD%\gaul.json;." --add-data "%CD%\travian\data;travian/data" ^
  --add-data "%BROWSERS%\chromium-1260;ms-playwright/chromium-1260" ^
  --add-data "%BROWSERS%\chromium_headless_shell-1260;ms-playwright/chromium_headless_shell-1260" ^
  --add-data "%BROWSERS%\ffmpeg-1013;ms-playwright/ffmpeg-1013" ^
  --add-data "%BROWSERS%\winldd-1007;ms-playwright/winldd-1007" ^
  --collect-all playwright "%CD%\windows_entry.py" || exit /b 1
echo Paket hazir. dist\Travian200 klasorunun tamamini saklayin.

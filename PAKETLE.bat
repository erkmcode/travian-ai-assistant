@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "EXE=%LocalAppData%\Programs\Python\Python315\python.exe"
if not exist "%EXE%" set "EXE=python"
"%EXE%" -m playwright --version || exit /b 1
if not defined TRAVIAN_BUILD_TOOLS if exist "%CD%\build\v300-tools\PyInstaller\__main__.py" set "TRAVIAN_BUILD_TOOLS=%CD%\build\v300-tools"
if not defined TRAVIAN_BUILD_TOOLS set "TRAVIAN_BUILD_TOOLS=%CD%\.build-tools"
if not exist "%TRAVIAN_BUILD_TOOLS%\PyInstaller\__main__.py" (
  "%EXE%" -m pip install --target "%TRAVIAN_BUILD_TOOLS%" pyinstaller==6.22.3 || exit /b 1
)
set "PYTHONPATH=%TRAVIAN_BUILD_TOOLS%"
set "PYINSTALLER_CONFIG_DIR=%CD%\build\cache341"
set "BROWSERS=%LOCALAPPDATA%\ms-playwright"
"%EXE%" -m PyInstaller --noconfirm --noupx --windowed --onedir --specpath build --name Travian341 ^
  --add-data "%CD%\gaul.json;." --add-data "%CD%\travian\data;travian/data" ^
  --add-data "%BROWSERS%\chromium-1260;ms-playwright/chromium-1260" ^
  --add-data "%BROWSERS%\chromium_headless_shell-1260;ms-playwright/chromium_headless_shell-1260" ^
  --add-data "%BROWSERS%\ffmpeg-1013;ms-playwright/ffmpeg-1013" ^
  --add-data "%BROWSERS%\winldd-1007;ms-playwright/winldd-1007" ^
  --collect-all playwright "%CD%\windows_entry.py" || exit /b 1
echo Paket hazir. dist\Travian341 klasorunun tamamini saklayin.

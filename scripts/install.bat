@echo off
:: Clash Node Lock - Windows Installer
:: Run as: install.bat
title Clash Node Lock Installer
echo ========================================
echo   Clash Node Lock - Windows Installer
echo ========================================
echo.

set "INSTALL_DIR=%USERPROFILE%\clash-node-lock"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"

:: 1. Check Python
echo [1/4] Checking Python...
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Python not found. Install from https://python.org
    echo Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)
python --version
echo.

:: 2. Download
echo [2/4] Downloading Clash Node Lock...
if exist "%INSTALL_DIR%" (
    echo Updating existing install...
    cd /d "%INSTALL_DIR%"
    git pull >nul 2>&1 || echo (git pull skipped)
) else (
    git clone https://github.com/platxuanpu/clash-node-lock.git "%INSTALL_DIR%" >nul 2>&1 || (
        echo git failed, trying download...
        mkdir "%INSTALL_DIR%" 2>nul
        powershell -Command "Invoke-WebRequest -Uri 'https://github.com/platxuanpu/clash-node-lock/archive/refs/heads/main.zip' -OutFile '%TEMP%\clash-node-lock.zip'"
        powershell -Command "Expand-Archive -Path '%TEMP%\clash-node-lock.zip' -DestinationPath '%TEMP%' -Force"
        xcopy /E /Y "%TEMP%\clash-node-lock-main\*" "%INSTALL_DIR%\" >nul
    )
)
echo Installed to: %INSTALL_DIR%
echo.

:: 3. Create startup shortcut
echo [3/4] Creating startup shortcut...
mkdir "%STARTUP_DIR%" 2>nul
set "VBS=%TEMP%\create_shortcut.vbs"
echo Set WshShell = CreateObject("WScript.Shell") > "%VBS%"
echo Set Shortcut = WshShell.CreateShortcut("%STARTUP_DIR%\ClashNodeLock.lnk") >> "%VBS%"
echo Shortcut.TargetPath = "pythonw.exe" >> "%VBS%"
echo Shortcut.Arguments = "-m clash_node_lock" >> "%VBS%"
echo Shortcut.WorkingDirectory = "%INSTALL_DIR%" >> "%VBS%"
echo Shortcut.WindowStyle = 7 >> "%VBS%"
echo Shortcut.Save >> "%VBS%"
cscript //nologo "%VBS%"
del "%VBS%"
echo Startup shortcut created
echo.

:: 4. Start daemon
echo [4/4] Starting daemon...
cd /d "%INSTALL_DIR%"
start /B pythonw -m clash_node_lock

echo.
echo ========================================
echo   Clash Node Lock installed!
echo   Starting on next login: Startup folder
echo   GUI: python %INSTALL_DIR%\main.py --gui
echo   Status: python -m clash_node_lock --status
echo   Stop: python -m clash_node_lock --stop
echo ========================================
pause
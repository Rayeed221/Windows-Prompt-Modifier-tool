@echo off
setlocal EnableDelayedExpansion

:: Set working directory to where this batch file is located
cd /d "%~dp0"

echo ============================================
echo    Pop-up Visualizer - Uninstallation
echo ============================================
echo.
echo Uninstalling from: %CD%
echo.

:: Ask for confirmation
set /p confirm="Are you sure you want to uninstall Pop-up Visualizer? (y/N): "
if /i not "%confirm%"=="y" (
    echo Uninstallation cancelled.
    echo.
    pause
    exit /b 0
)

echo.
echo Starting uninstallation process...
echo.

:: Stop any running Python processes (optional, be careful)
echo [1/3] Checking for running processes...
tasklist /fi "imagename eq python.exe" 2>nul | find /i "python.exe" >nul
if not errorlevel 1 (
    echo Warning: Python processes are running.
    echo Please close any running pop-up visualizer windows first.
    set /p proceed="Continue anyway? (y/N): "
    if /i not "!proceed!"=="y" (
        echo Uninstallation cancelled.
        pause
        exit /b 0
    )
)

:: Remove virtual environment
echo.
echo [2/3] Removing virtual environment...
if exist "win-env" (
    echo Removing win-env directory...
    rmdir /s /q "win-env"
    if exist "win-env" (
        echo Warning: Could not completely remove win-env directory
        echo Some files may be in use. Please restart and try again.
    ) else (
        echo ✓ Virtual environment removed
    )
) else (
    echo ✓ Virtual environment not found (already removed)
)

:: Remove cache files
echo.
echo [3/3] Cleaning up cache files...
if exist "__pycache__" (
    rmdir /s /q "__pycache__"
    echo ✓ Python cache removed
)

if exist "*.pyc" (
    del /q "*.pyc"
    echo ✓ Compiled Python files removed
)

:: Check for remaining files
echo.
echo Checking remaining files...
echo.
echo The following files will remain in: %CD%
echo - popup.py (main application)
echo - text_enhancer.py (helper module)
echo - requirements.txt (dependency list)
echo - install.bat, run.bat, uninstall.bat (batch files)
echo.

set /p remove_all="Do you want to remove ALL files including the application? (y/N): "
if /i "%remove_all%"=="y" (
    echo.
    echo Removing all application files...
    echo.
    
    :: Create a temporary script to delete everything including this batch file
    echo @echo off > temp_cleanup.bat
    echo cd /d "%CD%" >> temp_cleanup.bat
    echo timeout /t 2 /nobreak ^>nul >> temp_cleanup.bat
    echo del /q "popup.py" "text_enhancer.py" "requirements.txt" 2^>nul >> temp_cleanup.bat
    echo del /q "install.bat" "run.bat" "uninstall.bat" 2^>nul >> temp_cleanup.bat
    echo if exist "__pycache__" rmdir /s /q "__pycache__" 2^>nul >> temp_cleanup.bat
    echo echo. >> temp_cleanup.bat
    echo echo All files have been removed from: %CD% >> temp_cleanup.bat
    echo echo The folder itself remains - you can delete it manually if empty. >> temp_cleanup.bat
    echo echo Press any key to close... >> temp_cleanup.bat
    echo pause ^>nul >> temp_cleanup.bat
    echo del "temp_cleanup.bat" >> temp_cleanup.bat
    
    echo Complete removal will happen after this window closes...
    echo Target directory: %CD%
    echo.
    start temp_cleanup.bat
    exit /b 0
)

echo.
echo ============================================
echo    Uninstallation Complete!
echo ============================================
echo.
echo The virtual environment and cache files have been removed.
echo Application files remain for future use.
echo.
echo If you want to reinstall, just double-click 'install.bat'
echo.
echo Press any key to exit...
pause >nul
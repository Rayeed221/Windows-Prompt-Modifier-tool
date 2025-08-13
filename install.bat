@echo off
setlocal EnableDelayedExpansion

:: Set working directory to where this batch file is located
cd /d "%~dp0"

echo ============================================
echo    Pop-up Visualizer - Installation
echo ============================================
echo.
echo Current directory: %CD%
echo Setting up your pop-up visualizer...
echo.

:: Check if we have the required files
echo [1/5] Checking application files...
if not exist "popup.py" (
    echo ERROR: popup.py not found in current directory
    echo Make sure all files are extracted to the same folder
    pause
    exit /b 1
)
if not exist "requirements.txt" (
    echo ERROR: requirements.txt not found in current directory
    echo Make sure all files are extracted to the same folder
    pause
    exit /b 1
)
echo ✓ Application files found

:: Check if Python is installed
echo.
echo [2/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)
echo ✓ Python is installed

:: Create virtual environment if it doesn't exist
echo.
echo [3/5] Setting up virtual environment...
if not exist "win-env" (
    echo Creating virtual environment...
    python -m venv win-env
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo ✓ Virtual environment created
) else (
    echo ✓ Virtual environment already exists
)

:: Activate virtual environment and install requirements
echo.
echo [4/5] Installing dependencies...
call win-env\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    echo Make sure you have an active internet connection
    pause
    exit /b 1
)
echo ✓ Dependencies installed successfully

:: Test the installation
echo.
echo [5/5] Testing installation...
python -c "import tkinter; import requests; import keyboard; import pyperclip; print('All modules imported successfully')"
if errorlevel 1 (
    echo ERROR: Installation test failed
    pause
    exit /b 1
)
echo ✓ Installation test passed

echo.
echo ============================================
echo    Installation Complete!
echo ============================================
echo.
echo Your pop-up visualizer is ready to use!
echo Installation directory: %CD%
echo.
echo Next steps:
echo 1. Double-click 'run.bat' to start the application
echo 2. The application will create a popup window
echo 3. Use 'uninstall.bat' to remove the application
echo.
echo Note: You can move this entire folder anywhere and it will still work!
echo Press any key to exit...
pause >nul
@echo off
REM setup_windows.bat  -  One-shot setup for Windows
REM Usage: Double-click or run from Command Prompt in project folder

echo.
echo ==============================================
echo   Smart Surveillance System -- Setup (Windows)
echo ==============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Install from https://python.org
    pause
    exit /b 1
)

REM Create venv
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
pip install --upgrade pip --quiet

REM PyTorch with CUDA 12.1
echo.
echo Installing PyTorch with CUDA 12.1...
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121 --quiet

REM Project requirements
echo.
echo Installing project requirements...
pip install -r requirements.txt --quiet

REM Directories
echo.
echo Creating directories...
if not exist "recordings" mkdir recordings
if not exist "logs" mkdir logs
if not exist "models" mkdir models

REM Check
echo.
echo Running system check...
python test_system.py

echo.
echo ==============================================
echo   Setup complete!
echo.
echo   To start:
echo     venv\Scripts\activate
echo     python main.py
echo.
echo   Then open:  http://localhost:8000
echo ==============================================
pause

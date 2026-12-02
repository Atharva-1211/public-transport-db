
@echo off
setlocal

echo =====================================================================
echo  INTELLIGENT PUBLIC TRANSPORT MANAGEMENT SYSTEM - WINDOWS SETUP
echo =====================================================================
echo.

cd /d "%~dp0"

echo [1/5] Checking Python installation...

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found on PATH!
    pause
    exit /b 1
)

python --version
if errorlevel 1 (
    echo [ERROR] Python is not working!
    pause
    exit /b 1
)

echo.
echo [2/5] Setting up virtual environment...

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Virtual environment creation failed!
        pause
        exit /b 1
    )
    echo Virtual environment created successfully.
) else (
    echo Virtual environment already exists.
)

echo.
echo [3/5] Activating virtual environment...

call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] Could not activate virtual environment!
    pause
    exit /b 1
)

python -m pip install --upgrade pip

echo.
echo [4/5] Installing dependencies...

if not exist "requirements.txt" (
    echo [ERROR] requirements.txt not found!
    pause
    exit /b 1
)

python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Package installation failed!
    pause
    exit /b 1
)

echo Dependencies installed successfully!

echo.
echo [5/5] Checking environment configuration...

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo Environment file created.
        echo IMPORTANT: Configure your MySQL password in .env
    ) else (
        echo [ERROR] Neither .env nor .env.example exists!
        pause
        exit /b 1
    )
) else (
    echo Existing environment configuration preserved.
)

echo.
echo =====================================================================
echo  SETUP COMPLETED SUCCESSFULLY!
echo =====================================================================
echo.
echo NEXT STEPS:
echo  1. Configure your .env file.
echo  2. Verify MySQL is running.
echo  3. Run python check_setup.py
echo  4. Run run.bat to launch the application.
echo.

pause

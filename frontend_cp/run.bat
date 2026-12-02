
@echo off
setlocal

echo =====================================================================
echo  INTELLIGENT PUBLIC TRANSPORT MANAGEMENT SYSTEM
echo  Database-driven Transit Operations and Analytics
echo =====================================================================
echo.

cd /d "%~dp0"

:: Check virtual environment
if not exist ".venv\Scripts\activate.bat" goto NO_VENV

:: Activate virtual environment
echo Activating virtual environment...
call ".venv\Scripts\activate.bat"

:: Check environment file
if not exist ".env" goto NO_ENV

:: Run diagnostic
echo.
echo Running environment diagnostic check...
python check_setup.py --quick

if errorlevel 1 goto DIAGNOSTIC_WARNING

goto LAUNCH

:NO_VENV
echo [ERROR] Virtual environment not found!
echo Please run setup.bat first.
pause
exit /b 1

:NO_ENV
echo [WARNING] .env file not found!
echo Please create and configure your .env file first.
pause
exit /b 1

:DIAGNOSTIC_WARNING
echo.
echo [NOTICE] Diagnostic reported a warning.
echo Continuing to launch the application...
echo.

:LAUNCH
echo.
echo Launching Streamlit Dashboard...
echo URL: http://localhost:8501
echo Press Ctrl+C to stop the application.
echo =====================================================================
echo.

python -m streamlit run app.py --server.port 8501 --browser.gatherUsageStats false

if errorlevel 1 (
    echo.
    echo [ERROR] Application stopped unexpectedly.
    pause
)

endlocal

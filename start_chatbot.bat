@echo on
REM go to the folder where this .bat file is
cd /d "%~dp0"
echo Current folder: %cd%

REM === If you use a virtual env, ACTIVATE IT HERE ===
REM If your venv is named "venv", UNCOMMENT the next line:
REM call "%~dp0venv\Scripts\activate.bat"

REM If your venv is named ".venv", use this instead:
REM call "%~dp0.venv\Scripts\activate.bat"

echo.
echo Starting Uvicorn server...
python -m uvicorn backend:app --host 127.0.0.1 --port 8000 --reload

echo.
echo Server stopped. Exit code: %errorlevel%
pause
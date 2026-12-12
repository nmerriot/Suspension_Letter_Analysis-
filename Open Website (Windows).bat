@echo off
REM Double-click to open the Library Suspension Letter Analyzer in your web browser.
REM The first time, it installs what the site needs (about 1-2 minutes, internet required).
cd /d "%~dp0"
set PORT=5050
set URL=http://127.0.0.1:%PORT%
REM Keep the Python setup and saved totals outside this folder (OneDrive can offload synced folders).
set "HOMEDIR=%LOCALAPPDATA%\Library Suspension Letter Analyzer"
set "VENV=%HOMEDIR%\venv"
set "DATA_DIR=%HOMEDIR%\data"
if not exist "%DATA_DIR%" mkdir "%DATA_DIR%"
set PYTHONDONTWRITEBYTECODE=1
echo.
echo   Library Suspension Letter Analyzer
echo   ----------------------------------

set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" (where python >nul 2>nul && set PY=python)
if "%PY%"=="" goto nopython
%PY% -c "import sys; assert sys.version_info >= (3, 9)" >nul 2>nul || goto nopython

"%VENV%\Scripts\python" -c "import flask, pandas, pypdf, matplotlib, pygments" >nul 2>nul
if errorlevel 1 (
  echo   First-time setup: installing what the site needs. This takes 1-2 minutes...
  if exist "%VENV%" rmdir /s /q "%VENV%"
  %PY% -m venv "%VENV%" || goto failed
  "%VENV%\Scripts\python" -m pip install --quiet --disable-pip-version-check -r requirements.txt || goto failed
  echo   Setup complete.
)

echo.
echo   The website is opening in your browser at %URL%
echo   Keep this window open while you use the site. Close it when you're done.
echo.
start "" cmd /c "timeout /t 3 >nul & start %URL%"
"%VENV%\Scripts\python" app.py
goto end

:nopython
echo.
echo   This website needs Python 3 (free). Opening python.org...
echo   Install it (tick "Add Python to PATH"), then double-click this file again.
start https://www.python.org/downloads/
pause
goto end

:failed
echo.
echo   Setup failed. Check your internet connection and try again.
pause

:end

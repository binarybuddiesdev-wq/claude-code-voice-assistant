@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" 2>nul
if errorlevel 1 (
  echo Friday needs Python 3.10 or newer. Install it from https://www.python.org/downloads/ and run this again.
  pause
  exit /b 1
)
if not exist venv %PY% -m venv venv || goto :failed
echo Installing, this takes a minute...
venv\Scripts\python -m pip install --quiet --disable-pip-version-check -r requirements.txt || goto :failed
set "PYTHONUTF8=1"
venv\Scripts\python -m friday setup || goto :failed
pause
exit /b 0
:failed
echo Setup did not finish. The message above says why.
pause
exit /b 1

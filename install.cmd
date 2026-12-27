@echo off
setlocal
cd /d "%~dp0"
set "PY="
if exist python\python.exe set "PY=python\python.exe"
if defined PY goto :found
call :find_python
if defined PY goto :found
echo The assistant needs Python, a free program from python.org. It is not on this computer yet, or it is too old.
where winget >nul 2>nul || goto :no_python
choice /c YN /m "Install Python now"
if errorlevel 2 goto :no_python
winget install --id Python.Python.3.13 --exact --scope user
call :find_python
if defined PY goto :found
if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set "PY="%LocalAppData%\Programs\Python\Python313\python.exe""
if defined PY goto :found
:no_python
echo Install Python 3.12 or newer from https://www.python.org/downloads/ and then double-click install.cmd again.
pause
exit /b 1

:found
if not exist venv\Scripts\python.exe %PY% -m venv venv || goto :failed
echo Installing, this takes a minute...
venv\Scripts\python -m pip install --quiet --disable-pip-version-check --require-hashes -r requirements.txt || goto :failed
set "PYTHONUTF8=1"
if "%~1"=="--files-only" (
  venv\Scripts\python -I -X utf8 friday\run.py shim || goto :failed
  exit /b 0
)
venv\Scripts\python -I -X utf8 friday\run.py command setup || goto :failed
pause
exit /b 0

:failed
echo Setup did not finish. The message above says why. You can double-click install.cmd again to continue.
pause
exit /b 1

:find_python
set "PY="
for %%P in ("py -3" "python") do if not defined PY %%~P -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>nul && set "PY=%%~P"
exit /b 0

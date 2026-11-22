@echo off
rem Devin-zh-pack launcher (ASCII-only by design: batch files cannot reliably
rem carry Chinese across console codepages; the menu lives in install.py --menu)
rem NB: goto-style flow, zero parentheses anywhere -- a bare ")" inside an echo
rem within a parenthesized block closes the block early and corrupts control
rem flow (this broke the first launcher; keep it paren-free).
setlocal
cd /d "%~dp0"

set "PY="
if exist "%LOCALAPPDATA%\Python\bin\python.exe" set "PY=%LOCALAPPDATA%\Python\bin\python.exe"
if defined PY goto run
if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if defined PY goto run
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if defined PY goto run
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if defined PY goto run
if exist "%ProgramFiles%\Python314\python.exe" set "PY=%ProgramFiles%\Python314\python.exe"
if defined PY goto run
if exist "%ProgramFiles%\Python313\python.exe" set "PY=%ProgramFiles%\Python313\python.exe"
if defined PY goto run
if exist "%ProgramFiles%\Python312\python.exe" set "PY=%ProgramFiles%\Python312\python.exe"
if defined PY goto run

rem PATH probes as fallback, content-validated: accept only a real version
rem banner "Python 3.x" -- exit-code checks are unreliable (store stubs and
rem install-manager shims misbehave under redirected handles).
call :detect python
if defined PY goto run
call :detect "py -3"
if defined PY goto run

echo [X] Python not found. Install it first:  winget install Python.Python.3.12
echo     During setup, check "Add python.exe to PATH".
pause
exit /b 2

:run
%PY% install.py --menu
endlocal
exit /b 0

:detect
set "VER="
for /f "tokens=* usebackq" %%v in (`%~1 -V 2^>nul ^| findstr /r /c:"^Python [0-9]"`) do set "VER=%%v"
if defined VER set "PY=%~1"
goto :eof

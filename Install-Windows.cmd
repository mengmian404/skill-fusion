@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "NoDefaultCurrentDirectoryInExePath=1"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "SCRIPT=%~dp0install.py"
set "OPTION="
set "SILENT="
set "SHORTCUTS=--shortcuts"
:options
if "%~1"=="" goto parsed
if /i "%~1"=="--check" (
    set "OPTION=--check"
) else if /i "%~1"=="--no-pause" (
    set "SILENT=1"
) else if /i "%~1"=="--shortcuts" (
    set "SHORTCUTS=--shortcuts"
) else (
    echo Usage: Install-Windows.cmd [--check] [--shortcuts] [--no-pause]
    exit /b 2
)
shift
goto options
:parsed
set "RESULT=2"
echo Skill Fusion 1.4.0 - sf-new and sf-upgrade
echo Installs two standalone skills and backs up unmodified earlier releases.
echo Shared user skills folder by default. See README.md for client-specific folders.
if not exist "%SCRIPT%" goto incomplete
if not exist "%~dp0skills\skill-fusion\SKILL.md" goto incomplete
set "PYEXE=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
call :try_python
if not errorlevel 1 goto run
for %%G in (py.exe) do set "PYEXE=%%~$PATH:G"
if not defined PYEXE goto standard
"%PYEXE%" -3 -X utf8 -I -B -S -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if not errorlevel 1 goto launcher
:standard
for %%G in (python.exe) do set "PYEXE=%%~$PATH:G"
call :try_python
if not errorlevel 1 goto run
for %%G in (python3.exe) do set "PYEXE=%%~$PATH:G"
call :try_python
if not errorlevel 1 goto run
echo Could not find Python 3.10 or newer. Use the skills CLI in README.md.
goto done
:incomplete
echo Please extract the entire ZIP first. Keep the skills folder beside this file.
goto done
:launcher
"%PYEXE%" -3 -X utf8 -I -B -S "%SCRIPT%" %OPTION% %SHORTCUTS%
set "RESULT=%ERRORLEVEL%"
goto done
:run
"%PYEXE%" -X utf8 -I -B -S "%SCRIPT%" %OPTION% %SHORTCUTS%
set "RESULT=%ERRORLEVEL%"
goto done
:try_python
if not defined PYEXE exit /b 1
if not exist "%PYEXE%" exit /b 1
if /i "%PYEXE%"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" exit /b 1
if /i "%PYEXE%"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python3.exe" exit /b 1
"%PYEXE%" -X utf8 -I -B -S -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
exit /b %ERRORLEVEL%
:done
if not "%RESULT%"=="0" echo Installation stopped. See README.md or use the skills CLI.
if not defined SILENT pause
exit /b %RESULT%

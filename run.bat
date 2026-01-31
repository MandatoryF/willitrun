@echo off
setlocal

REM Always run from the folder this .bat is in
cd /d "%~dp0"

REM Prefer "py" launcher if available, else fallback to "python"
where py >nul 2>&1
if %errorlevel%==0 (
  py main.py
) else (
  python main.py
)

echo.
echo Press any key to close...
pause >nul

endlocal

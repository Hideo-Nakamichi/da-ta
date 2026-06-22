@echo off
chcp 65001 >nul
setlocal
set "HUB=%~dp0"
if "%HUB:~-1%"=="\" set "HUB=%HUB:~0,-1%"
set "PROJECT=__PROJECT__"
for /f "tokens=1,* delims==" %%a in ('findstr /i "^month=" "%HUB%\hub-config.ini"') do set "DEFAULT_MONTH=%%b"
set "MONTH=%~1"
if "%MONTH%"=="" set /p MONTH=Month YYYY-MM [default]: 
if "%MONTH%"=="" set MONTH=%DEFAULT_MONTH%
cd /d "%PROJECT%"
if not exist ".venv\Scripts\activate.bat" (
  echo ERROR: venv not found in %PROJECT%
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
generate-report draft --month %MONTH% --data-dir "%HUB%\csv"
echo.
echo Done. Check 所見 on Google Sheet, save csv, then run 2-generate.bat
pause

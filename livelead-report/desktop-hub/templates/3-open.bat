@echo off
chcp 65001 >nul
setlocal
set "HUB=%~dp0"
if "%HUB:~-1%"=="\" set "HUB=%HUB:~0,-1%"
for /f "tokens=1,* delims==" %%a in ('findstr /i "^month=" "%HUB%\hub-config.ini"') do set "DEFAULT_MONTH=%%b"
set "MONTH=%~1"
if "%MONTH%"=="" set /p MONTH=Month YYYY-MM [default]: 
if "%MONTH%"=="" set MONTH=%DEFAULT_MONTH%
set "HTML=%HUB%\reports\%MONTH%\index.html"
if not exist "%HTML%" (
  echo ERROR: Run 2-generate.bat first
  pause
  exit /b 1
)
start "" "%HTML%"

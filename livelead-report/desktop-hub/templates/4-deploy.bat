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

call .venv\Scripts\activate.bat

generate-report deploy --month %MONTH% --hub "%HUB%"

if errorlevel 1 goto fail

echo.

echo URL recorded in published-urls.csv and publish-site.url

pause

exit /b 0

:fail

echo Deploy failed

pause

exit /b 1

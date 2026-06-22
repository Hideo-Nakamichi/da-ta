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

set "NARR=%HUB%\reports\%MONTH%\narrative-edits.json"

if not exist "%NARR%" (

  echo ERROR: %NARR% not found

  echo Save narrative-edits.json from the report first.

  pause

  exit /b 1

)

generate-report save --month %MONTH% --hub "%HUB%" --narrative-file "%NARR%" --regenerate

if errorlevel 1 goto fail

echo.

echo Saved to Google Sheet and csv. HTML regenerated.

pause

exit /b 0

:fail

echo Save failed

pause

exit /b 1

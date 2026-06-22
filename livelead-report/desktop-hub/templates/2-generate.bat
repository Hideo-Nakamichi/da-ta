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

  echo ERROR: venv not found

  pause

  exit /b 1

)

call .venv\Scripts\activate.bat

if not exist "%HUB%\reports\%MONTH%" mkdir "%HUB%\reports\%MONTH%"

generate-report generate --month %MONTH% --hub "%HUB%" --llm --output "%HUB%\reports\%MONTH%\index.html"

if errorlevel 1 goto fail

echo.

echo Done: %HUB%reports\%MONTH%\index.html

echo Next: 3-open.bat %MONTH%  ^(edit^)  -^>  5-save.bat  -^>  4-deploy.bat

pause

exit /b 0

:fail

echo Generate failed

pause

exit /b 1


@echo off
title TQM Pharm Enterprise - Web Server
cd /d "%~dp0"

echo ====================================================================
echo   Launching TQM Pharm Enterprise Website Server...
echo ====================================================================

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" web_app.py %*
    goto :eof
)

where uv >nul 2>nul
if %ERRORLEVEL%==0 (
    uv run python web_app.py %*
    goto :eof
)

python web_app.py %*
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [Notice] Python web server did not start cleanly.
    echo Opening standalone website directly in your browser instead...
    if exist "website\index.html" start "" "website\index.html"
    pause
)

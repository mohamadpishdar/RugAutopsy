@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 collect_12_months.py) else (python collect_12_months.py)
echo.
pause

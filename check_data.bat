@echo off
cd /d "%~dp0"
if "%~1"=="" (
    .venv\Scripts\python.exe scripts\check_data.py data\my_reviews.csv
) else (
    .venv\Scripts\python.exe scripts\check_data.py "%~1"
)
pause

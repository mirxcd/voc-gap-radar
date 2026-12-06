@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Creating virtual environment...
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\python.exe -m pip install -r requirements.txt
) else (
    .venv\Scripts\python.exe -c "import streamlit" >nul 2>&1
    if errorlevel 1 (
        echo [1/2] Installing dependencies...
        .venv\Scripts\python.exe -m pip install -r requirements.txt
    )
)

echo [2/2] Starting VOC Gap Radar...
.venv\Scripts\python.exe -m streamlit run app.py

pause

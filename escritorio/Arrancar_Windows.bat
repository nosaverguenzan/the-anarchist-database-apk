@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] No se detecta Python 3. Instalalo desde https://python.org marcando "Add Python to PATH".
    pause
    exit /b 1
)
if not exist "cartuchos" mkdir "cartuchos"
start "" "http://127.0.0.1:8080"
python src\app_offline.py
pause

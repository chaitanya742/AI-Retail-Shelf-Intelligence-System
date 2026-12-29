@echo off
setlocal
cd /d "%~dp0"

set "PYTHON="

for %%P in (
  "C:\Users\asus\AppData\Local\Programs\Python\Python312\python.exe"
  "C:\Users\asus\AppData\Local\Microsoft\WindowsApps\python.exe"
  "C:\Program Files\Python312\python.exe"
  "C:\Program Files\Python311\python.exe"
  "C:\Program Files\Python310\python.exe"
) do (
  if exist "%%~P" (
    set "PYTHON=%%~P"
    goto found_python
  )
)

:found_python
if "%PYTHON%"=="" (
  echo Python was not found in the usual Windows install locations.
  echo Please install Python 3.10+ and rerun this script.
  pause
  exit /b 1
)

echo Using Python: %PYTHON%
"%PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency install failed.
  pause
  exit /b 1
)

set "PORT=8501"
for %%P in (8501 8502 8503 8504 8505) do (
  netstat -ano | findstr ":%%P " >nul 2>&1
  if errorlevel 1 (
    set "PORT=%%P"
    goto start_app
  )
)

:start_app
echo Starting Streamlit on port %PORT%
"%PYTHON%" -m streamlit run app.py --server.address 0.0.0.0 --server.port %PORT%

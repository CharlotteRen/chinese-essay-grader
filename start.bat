@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto fail
)
.venv\Scripts\python -c "import backend.main,rapidocr,openai,uvicorn" 2>nul
if errorlevel 1 (
  .venv\Scripts\python -m pip install -i https://pypi.org/simple -r backend\requirements.txt || goto fail
)
if not exist frontend\node_modules\.bin\vite.cmd (
  call npm --prefix frontend ci || goto fail
)
call npm --prefix frontend run build || goto fail
.venv\Scripts\python -m backend.launch
:fail
pause

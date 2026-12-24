@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto fail
)
.venv\Scripts\python -c "import backend.main,rapidocr,openai,uvicorn" 2>nul
if errorlevel 1 (
  .venv\Scripts\python -m pip install -i https://pypi.org/simple -r backend\requirements.txt || goto fail
)
if not exist frontend\node_modules\@vitejs\plugin-react\package.json (
  call npm --prefix frontend ci --include=dev || goto fail
)
call npm --prefix frontend run dev || goto fail
exit /b 0
:fail
pause
exit /b 1

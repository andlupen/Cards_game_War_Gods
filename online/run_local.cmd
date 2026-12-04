@echo off
rem Локальний тест Mini App на Windows: http://127.0.0.1:8300/?dev=Андрій
cd /d "%~dp0"
set ALLOW_DEV=1
set PYTHONUTF8=1
python -m uvicorn server:app --host 127.0.0.1 --port 8300

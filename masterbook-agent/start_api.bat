@echo off
title Masterbook API
cd /d D:\MagangHub\Agent\masterbook-agent
if not exist logs mkdir logs
call .venv\Scripts\activate.bat

:loop
echo [%date% %time%] menjalankan API...
uvicorn api.main:app --host 127.0.0.1 --port 8000 --env-file .env >> logs\api.log 2>&1
echo [%date% %time%] API berhenti, mulai ulang dalam 5 detik. Tutup jendela ini untuk berhenti.
timeout /t 5 /nobreak >nul
goto loop
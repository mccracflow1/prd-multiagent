@echo off
call .venv\Scripts\activate.bat
uvicorn app.main:app --host 0.0.0.0 --port 5001 --reload

@echo off
cd /d C:\Users\spoorthiks\Projects\ai-data-governance-copilot\backend
set DATABASE_URL=sqlite+aiosqlite:///./governance.db
C:\Users\spoorthiks\Projects\ai-data-governance-copilot\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 1>>C:\Users\spoorthiks\Projects\ai-data-governance-copilot\backend.log 2>>C:\Users\spoorthiks\Projects\ai-data-governance-copilot\backend.err

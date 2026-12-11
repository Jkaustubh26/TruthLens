# TruthLens
Evidence-first local investigation. Not a truth oracle.
## Windows setup
Python 3.11 and Node LTS required. From repo:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```
Second terminal: cd frontend; npm ci; npm run dev. Open http://localhost:5173.
Search queries leave device; avoid private details. No cloud AI or paid API. Tests: .venv\Scripts\python.exe -m pytest backend/tests -q.


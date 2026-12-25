# Bond Atlas | Indian corporate bond analytics

Phase 1 provides a responsive navigation shell, persistent theme and a live Django/PostgreSQL connection indicator. Financial modules are previews. There are no market feeds, prediction models or user accounts in this phase.

## Windows development

Tested with Python 3.12, Node 26, npm 11 and PostgreSQL 18. Use PowerShell from the repository root. For a new checkout, install dependencies once.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
```

Start the local database and API in terminal one.

```powershell
.\.venv\Scripts\python.exe local_db.py
.\.venv\Scripts\python.exe backend/manage.py migrate
.\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8000
```

The helper creates .env and an isolated loopback-only cluster in .local on port 55432. Keep both private and together. Set PG_BIN if the PostgreSQL tools are outside the standard Windows PostgreSQL 18 bin directory. Stop this cluster with `.\.venv\Scripts\python.exe local_db.py stop`. For a separately managed database, skip the helper, copy .env.example to .env and set credentials, database details and a unique Django secret.

Start Vite in terminal two.

```powershell
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173. The browser requests http://127.0.0.1:8000/api/v1/health/ every 30 seconds. Override VITE_API_URL in frontend/.env for another API base including /api/v1/. Set FRONTEND_ORIGINS in the root .env to the exact comma-separated frontend origins. Settings target local development only.

## Verification

With the local database running, execute from the repository root. Playwright uses installed Edge and starts temporary servers if needed.

```powershell
Set-Location backend
..\.venv\Scripts\python.exe manage.py test
Set-Location ../frontend
npm.cmd run build
npx.cmd playwright test
```

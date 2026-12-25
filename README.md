# Bond Atlas | Indian corporate bond analytics

Phase 1 provides a responsive navigation shell, persistent theme and a live Django/PostgreSQL connection indicator. Financial modules are previews. Phase 2 adds accounts, the demo market catalog, overview APIs and protected ingestion. Phase 3 connects the overview, explorer and bond details to those APIs. No live data or trained models are connected.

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
.\.venv\Scripts\python.exe backend/manage.py seed_demo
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
..\.venv\Scripts\python.exe manage.py test --settings=config.test_local
Set-Location ../frontend
npm.cmd run build
npx.cmd playwright test
```

## Phase 2 API

With Django running, visit [Swagger UI](http://127.0.0.1:8000/api/v1/docs/) or [OpenAPI](http://127.0.0.1:8000/api/v1/schema/). All routes below are relative to /api/v1/. The test settings use the isolated local cluster administrator to create and remove a temporary test database. Never use these settings for serving requests.

### Accounts

1. Guests can read demo data without signing in. POST auth/register/ with username and password creates an investor. Create a staff administrator from the backend directory with `..\.venv\Scripts\python.exe manage.py createsuperuser`.
2. GET auth/csrf/ and pass csrfToken as X-CSRFToken to login, refresh and logout. Include credentials on browser requests and use the same hostname for both servers (127.0.0.1 in the commands above).
3. POST auth/login/ with username and password. Keep the returned access token in memory. GET auth/me/ with an Authorization header containing Bearer followed by the access token.
4. POST auth/refresh/ to rotate the HttpOnly refresh cookie. POST auth/logout/ to revoke it and discard the access token client-side. Issued access tokens expire after five minutes.

### Synthetic market

The seed command is repeatable. It creates 32 fictional issuers, 160 securities, 15,275 trades and 1,155 benchmark observations across 105 weekly dates from January 2024 through December 2025. Some prices are intentionally absent. Names and ISIN-shaped identifiers are illustrative. Planned sources have no active connections.

- GET bonds/ or bonds/search/ supports search, issuer, isin, rating, sector, maturity, maturity__gte, maturity__lte, ordering and page. Pages contain 25 records. Append an ISIN and slash for details, then history/ or similar/. History supports date__gte and date__lte. Similarity uses matching sector or latest rating.
- GET dashboard/ followed by overview/, yield-curve/, spread-trends/, rating-distribution/ or maturity-distribution/. Optional start and end use ISO dates. The default window ends on the latest available curve and looks back 365 days. Optional isin limits corporate observations.
- Snapshot averages give each unmatured security with a trade in the window equal weight. Trends average eligible trades per day. Spreads use percentage-point yields, a same-day linear benchmark interpolation in months (actual days divided by 365 times 12), and 100 basis points per percentage point. Outside the curve, spreads are null and excluded. Prices are per 100 of face value using illustrative semiannual discounting.
- GET data/sources/ lists demonstration and planned sources.

### Ingestion

Staff only. Register a distinct imported source in Django shell with `from market.models import Source; Source.objects.create(name="Lab import", status="imported")`. POST ingestion/bonds/, ingestion/trades/ or ingestion/gsec/ using an envelope such as the following synthetic example for ingestion/gsec/.

```json
{"source":"Lab import","batch":"example-001","records":[{"date":"2025-01-06","tenor_months":60,"ytm":"6.50"}]}
```

Bond records require isin, issuer, sector, name, coupon, maturity and face_value. issue_date is optional. Trades require an existing imported or verified isin, date, external_id and ytm. price and volume are optional. G-Sec records may include price. Use up to 1,000 records per atomic batch. Reusing an accepted batch ID for the same source and kind is rejected. Trade IDs must be unique within a source. GET ingestion/status/ lists accepted batches and record-level validation failures. Imported records stay outside the public demo catalog.

## Phase 3 dashboard

Open / for the four market indicators and interactive charts. Select a rating or maturity bar to inspect its constituents. The explorer at /bonds preserves filters in the URL. Snapshot requests accept as_of and optional start, matched=true and bucket (years to maturity). Detail pages show the latest observation. Change the performance metric and dates to review historical trades. Credit bands illustrate a rating grouping only. Liquidity scoring, prediction and explanation outputs remain future work. Run the browser tests after seeding the demo database.

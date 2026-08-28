# Daily Expense API — Backend V1

FastAPI + PostgreSQL + SQLAlchemy + Alembic backend for a personal expense app.
Handles manually entered expenses and auto-captured payment transactions detected
by the Flutter app (notification / SMS). Official eSewa / Khalti / bank API
integrations are **not** in V1, but the architecture is ready for them.

## Architecture

```
API (app/api)            thin HTTP layer, auth, validation
  └── Services (app/services)   business logic, one module per domain
        └── Models (app/models)      SQLAlchemy ORM
        └── Integrations (app/integrations)   payment-provider connectors
```

**Key decision:** the core transaction service knows nothing about eSewa/Khalti/
banks. Every provider connector implements `PaymentProvider` and returns a
`NormalizedTransaction`; the transaction service only ever consumes that shape.
Adding an official integration in V2 = add one subclass in `app/integrations/`,
implement `fetch_transactions`, register it. Models, API, and services do not
change.

```
eSewa / Khalti / Bank / SMS
        ↓
Flutter app  → POST /api/v1/transactions/detected
        ↓
Connector (app/integrations)  →  NormalizedTransaction
        ↓
transaction_service.ingest_detected
        ↓  validate → dedupe → resolve payment source → categorize
PostgreSQL
```

## Layout

```
app/
  core/         config, database, security (JWT + bcrypt), exceptions
  models/       users, categories, payment_sources, transactions, budgets
  schemas/      Pydantic request/response models
  api/routes/   auth, users, categories, payment_sources, transactions,
                budgets, dashboard, reports
  services/     auth, category, payment_source, transaction, budget, report,
                categorization (rules), duplicate_detection
  integrations/ base (PaymentProvider), notification (generic V1 connector),
                esewa, khalti, connectips, registry
migrations/     Alembic (revision 0001_initial)
tests/          pytest (SQLite in-memory)
```

## Running

### Docker (recommended)

```bash
cp .env.example .env          # edit SECRET_KEY
docker compose up --build
# API:  http://localhost:8000/docs
```

Migrations run automatically on container start (`alembic upgrade head`).

### Local without Docker (fastest — SQLite)

```powershell
python -m venv .venv ; .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# in .env, uncomment:  DATABASE_URL=sqlite:///./dev.db
alembic upgrade head
uvicorn app.main:app --reload      # http://localhost:8000/docs
```

### Local with Postgres

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# start Postgres (or: docker compose up db) and leave DATABASE_URL commented
alembic upgrade head
uvicorn app.main:app --reload
```

## Tests

```bash
pip install pytest httpx
pytest
```

Tests use SQLite in-memory, no Postgres needed.

## API (prefix `/api/v1`)

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/register` | returns access + refresh tokens, seeds default categories |
| POST | `/auth/login` | |
| POST | `/auth/refresh` | body `{ "refresh_token": "..." }` |
| POST | `/auth/logout` | stateless (client discards tokens) |
| GET  | `/users/me` | |
| GET/POST | `/categories` | |
| PUT/DELETE | `/categories/{id}` | |
| GET/POST | `/payment-sources` | |
| PUT/DELETE | `/payment-sources/{id}` | |
| GET | `/payment-sources/providers` | V1 provider slugs |
| GET | `/transactions` | `?page&limit&category_id&provider&transaction_type&start_date&end_date` |
| POST | `/transactions` | manual entry, `source=MANUAL` forced |
| POST | `/transactions/detected` | auto-captured; idempotent, returns `{duplicate, transaction}` |
| GET/PUT/DELETE | `/transactions/{id}` | user-scoped (404 for other users) |
| GET/POST | `/budgets` | GET returns spent / remaining / percent_used |
| PUT/DELETE | `/budgets/{id}` | |
| GET | `/dashboard` | month totals, today, budget, top 5 categories |
| GET | `/reports/monthly` | `?month=YYYY-MM`; category / daily / provider breakdown |

### `POST /transactions/detected` payload

```json
{
  "amount": 850,
  "currency": "NPR",
  "merchant": "XYZ Store",
  "provider": "ESEWA",
  "status": "SUCCESS",
  "source": "NOTIFICATION",
  "transaction_date": "2026-08-27T11:20:00+05:45",
  "external_reference": "abc123",
  "raw_message": "Your account is debited by NPR 850 ..."
}
```

## Duplicate detection

1. **Strong** — same `(user, external_reference)` → duplicate.
2. **Heuristic** — same user + provider + amount + merchant within
   `DUPLICATE_WINDOW_SECONDS` (default 180s) → duplicate.

Duplicates are never inserted; the existing transaction is returned with
`duplicate: true`.

## Auto categorization

Rule-based (`app/services/categorization.py`): merchant substring → category
name → user's category id. Unmatched transactions are left uncategorized.
AI categorization is a V2 fallback at the same call site.

## Security notes

- Passwords hashed with bcrypt; JWT access + refresh tokens.
- Every query is scoped to the authenticated user.
- **Never stored:** bank/wallet passwords, PIN, OTP, CVV. Only
  amount + merchant + provider + date + status + category.
- Tighten `CORSMiddleware` origins and set a strong `SECRET_KEY` before prod.

## V2 hooks (not built)

- `PaymentProvider.fetch_transactions` for official eSewa/Khalti/ConnectIPS/bank APIs
- Redis + ARQ/Celery for background sync jobs
- Token denylist for real logout
- AI categorization, recurring payments, refund detection

# dailyexpesne-backend

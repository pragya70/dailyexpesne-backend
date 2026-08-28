# Deployment

CI/CD lives in [.github/workflows/ci.yml](.github/workflows/ci.yml).

| Job | When | Does |
|-----|------|------|
| `lint-test` | every push & PR | `ruff check .` + `pytest` (Python 3.12) |
| `docker`    | after `lint-test` | `docker build` sanity check |
| `deploy`    | push to `main` only | rsync code to cPanel over SSH, install deps, migrate, restart |

## One-time cPanel setup

1. **Setup Python App** (cPanel → *Setup Python App*)
   - Python 3.12, application root = the deploy path.
   - Startup file `passenger_wsgi.py`, entry point `application` (this repo ships
     that file — it wraps the ASGI app for Passenger via `a2wsgi`).
   - Note the virtualenv path it prints, e.g.
     `/home/<user>/virtualenv/<app>/3.12/bin/python`.
2. Create `.env` **on the server** in the application root (never committed):
   ```
   DATABASE_URL=postgresql+psycopg2://USER:PASS@localhost:5432/DBNAME
   SECRET_KEY=<random 32+ chars>
   REDIS_URL=redis://localhost:6379/0
   ENVIRONMENT=production
   DUPLICATE_WINDOW_SECONDS=180
   RECONCILE_WINDOW_SECONDS=86400
   ```
3. **SSH key**: generate a keypair, add the public key to cPanel → *SSH Access →
   Manage SSH Keys → Authorize*. Keep the private key for the secret below.

## GitHub repo secrets (Settings → Secrets and variables → Actions)

| Secret | Example | Notes |
|--------|---------|-------|
| `SSH_HOST` | `server123.web-hosting.com` | cPanel SSH host |
| `SSH_PORT` | `21098` | omit if 22 |
| `SSH_USER` | `myuser` | cPanel account user |
| `SSH_PRIVATE_KEY` | `-----BEGIN OPENSSH PRIVATE KEY----- …` | the authorized key |
| `DEPLOY_PATH` | `/home/myuser/api.example.com` | Python App application root |
| `PYTHON_BIN` | `/home/myuser/virtualenv/api.example.com/3.12/bin/python` | venv python |

Also add an **Environment** named `production` (Settings → Environments) if you
want a manual approval gate before deploys.

## What the deploy job does not touch

`.env`, the virtualenv, `dev.db`, and the database. Rollback = re-run the
workflow on an earlier green commit, or `git revert` + push.

## Manual one-off: fix legacy mis-captured transactions

After deploying the reconciliation change once:

```
cd $DEPLOY_PATH
$PYTHON_BIN -m app.scripts.reconcile_captures --dry-run   # preview
$PYTHON_BIN -m app.scripts.reconcile_captures             # apply
```

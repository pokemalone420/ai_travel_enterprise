# AI Travel Enterprise (scaffold)

This folder contains a scaffold for the AI Travel Enterprise backend (FastAPI).

Quick start

1. Create a virtual env and install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. Run the backend:

```bash
uvicorn ai_travel_enterprise.backend.main:app --reload

API endpoints:

- `/` health
- `/flight` sample flight recommendation
- `/user` sample user rewards

Automation scripts
------------------

Several convenience scripts were added under `scripts/` to simplify local development:

- `scripts/start-redis.ps1` — Start Redis in Docker (PowerShell)
- `scripts/start-backend.ps1` — Activate venv and run the backend (PowerShell)
- `scripts/start-frontend.ps1` — Start the Next.js frontend (PowerShell)
- `scripts/run-tests.ps1` — Run the full `pytest` suite with `PYTHONPATH` set (PowerShell)
- `scripts/create-pr.sh` — Create a branch, push it and open a PR via `gh` (POSIX shell)

Examples

PowerShell (Windows):

```powershell
# start Redis
powershell -File scripts\start-redis.ps1

# start backend (in a new terminal tab)
powershell -File scripts\start-backend.ps1

# start frontend
powershell -File scripts\start-frontend.ps1

# run tests
powershell -File scripts\run-tests.ps1
```

POSIX/Make (macOS / Linux / WSL):

```bash
# start redis
make redis

# start backend
make backend

# start frontend
make frontend

# run tests
make test

# create a PR (requires gh)
make pr
```

Notes
- The PowerShell scripts assume a `.venv` virtual environment exists in the repository root. Run `python -m venv .venv` and install dependencies first.
- The `Makefile` uses Unix-style activation paths. On Windows use the PowerShell scripts instead.

If you'd like, I can add a VS Code `tasks.json` to run these from the Run/Debug panel or add a single `dev` script that orchestrates backend+frontend in parallel.

GitHub Secrets & Branch Protection

- To use real credentials in CI, add the following repository secrets in GitHub: `AMADEUS_CLIENT_ID`, `AMADEUS_CLIENT_SECRET`, `STRIPE_SECRET`, `STRIPE_PUBLISHABLE`, `STRIPE_WEBHOOK_SECRET`.
- In your GitHub repo settings → Branches, create a branch protection rule for `main` that requires the `CI` workflow to pass before merging. Also enable required reviews if desired.

Automated tests

- A minimal test suite is included at `backend/tests/` that exercises the API routes. The CI workflow runs these tests on push/PR.

Stripe CLI & local webhook testing

1. Install the Stripe CLI: https://stripe.com/docs/stripe-cli

2. Start local webhook forwarding (from repo root):

```bash
# forward events to your local backend
stripe listen --forward-to localhost:8000/stripe/webhook
```

3. Trigger a test event:

```bash
stripe trigger payment_intent.succeeded
```

Note: capture the `STRIPE_WEBHOOK_SECRET` shown by the `stripe listen` command and set it in your GitHub Secrets to allow CI to validate webhooks if you require that.

Retry & circuit-breaker behavior

- Integrations use a small retry helper and an in-process circuit-breaker to avoid repeated failing calls. The defaults are conservative (3 retries, short backoff) and can be tuned in `backend/utils/retry_cb.py`.

Redis circuit-breaker (atomic + metrics)

- The Redis-backed circuit-breaker now uses an atomic Lua script to increment failure counts and open the circuit in a single operation. This reduces race conditions when multiple instances are running.
- Prometheus metrics are exposed at `GET /metrics` (if `prometheus_client` is installed) and include `cb_failures_total`, `cb_opens_total`, and `cb_is_open` with a `service` label.
- To enable Redis in your environment, set `REDIS_URL` (e.g., `redis://localhost:6379`). CI provides Redis for tests.


Integrations


1. Copy `.env.example` to `.env` and set real keys for `AMADEUS_API_KEY` and `STRIPE_SECRET` when available.

2. Example endpoints:


Amadeus (live)

- To enable the Amadeus OAuth flow set `AMADEUS_CLIENT_ID` and `AMADEUS_CLIENT_SECRET` (and optionally `AMADEUS_API_KEY` for alternate auth).
- The `/flights-live` endpoint will call Amadeus and return a simplified `offers` list when configured.

Stripe (payments)

- Set `STRIPE_SECRET` and `STRIPE_PUBLISHABLE` to enable real payments, and `STRIPE_WEBHOOK_SECRET` to verify webhooks.
- A sample checkout page is available at `http://localhost:3000/pay` once the frontend is running.
```

API endpoints:

- `/` health
- `/flight` sample flight recommendation
- `/user` sample user rewards

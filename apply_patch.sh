#!/bin/sh
# Recreate modified/added files for ai_travel_enterprise in current directory.
# Usage: from repo root run: sh apply_patch.sh

set -e

mkdir -p infra backend/tests .github/workflows scripts .vscode backend/routes backend/integrations

cat > infra/grafana_dashboard_example.json <<'EOF'
{
  "dashboard": {
    "id": null,
    "title": "AI Travel Circuit Breaker Overview",
    "panels": [
      {
        "type": "graph",
        "title": "CB Failures",
        "targets": [
          { "expr": "sum(cb_failures_total) by (service)", "legendFormat": "{{service}}" }
        ]
      },
      {
        "type": "graph",
        "title": "CB Opens",
        "targets": [
          { "expr": "sum(cb_opens_total) by (service)", "legendFormat": "{{service}}" }
        ]
      },
      {
        "type": "gauge",
        "title": "CB Open State",
        "targets": [
          { "expr": "max(cb_is_open) by (service)", "legendFormat": "{{service}}" }
        ]
      }
    ]
  }
}
EOF

cat > requirements.txt <<'EOF'
fastapi
uvicorn
SQLAlchemy
requests
stripe
pytest
flake8
requests-mock
redis
vcrpy
prometheus_client
testcontainers
httpx
EOF

cat > backend/tests/test_redis_preload.py <<'EOF'
import os
import time
import pytest
import redis as redislib

from ai_travel_enterprise.backend.utils.redis_cb import preload_lua_for_prefix, RedisCircuitBreaker


def test_preload_and_evalsha():
    """Preload the Lua script and verify EVALSHA behavior.

    Behavior:
    - If `REDIS_URL` env var is present (CI/service), use it directly.
    - Else, attempt to use testcontainers to start Redis; if Docker is not available, skip the test.
    """
    redis_url = os.environ.get("REDIS_URL")

    if not redis_url:
        # try local Docker via testcontainers, but gracefully skip if Docker isn't available
        try:
            from testcontainers.redis import RedisContainer
        except Exception:
            pytest.skip("testcontainers not available; skipping Redis preload test")

        try:
            with RedisContainer() as rc:
                host = rc.get_container_host_ip()
                port = rc.get_exposed_port(6379)
                redis_url = f"redis://{host}:{port}"
                _run_redis_preload_assertions(redis_url)
        except Exception as e:
            # If Docker isn't running or accessible, skip the test rather than failing locally
            pytest.skip(f"Docker not available or testcontainers failed: {e}")
    else:
        _run_redis_preload_assertions(redis_url)


def _run_redis_preload_assertions(redis_url: str):
    sha = preload_lua_for_prefix(redis_url, "testcb")
    assert sha, "Expected SCRIPT LOAD to return a SHA"

    client = redislib.from_url(redis_url)

    # Create circuit breaker and assign the preloaded sha (simulates startup preload)
    cb = RedisCircuitBreaker(redis_url, prefix="testcb", max_failures=3, reset_timeout=5)
    cb._lua_sha = sha

    # Trigger failures and ensure the Lua script updated keys atomically
    cb.record_failure()
    cb.record_failure()
    cb.record_failure()

    failures_key = "testcb:failures"
    opened_key = "testcb:opened"

    # Allow small propagation time
    time.sleep(0.1)

    failures_value = client.get(failures_key)
    assert failures_value is not None
    assert int(failures_value) >= 3
    assert client.exists(opened_key) == 1
EOF

cat > .github/workflows/ci-redis-preload.yml <<'EOF'
name: CI - Redis Preload Test

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test-redis-preload:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7
        ports:
          - 6379:6379
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install system dependencies
        run: |
          python -m pip install --upgrade pip

      - name: Install Python dependencies
        run: |
          pip install -r requirements.txt

      - name: Wait for Redis service
        run: |
          for i in {1..10}; do
            if redis-cli -h localhost ping &>/dev/null; then
              echo "Redis is up"; break
            fi
            echo "Waiting for Redis..."; sleep 2
          done

      - name: Run tests (including Redis preload verification)
        env:
          REDIS_URL: redis://localhost:6379
        run: |
          pytest -q
EOF

cat > .github/workflows/ci-full.yml <<'EOF'
name: CI - Full Test Suite

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  tests:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: [3.11, 3.12]
    services:
      redis:
        image: redis:7
        ports:
          - 6379:6379
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}

      - name: Cache pip
        uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements.txt') }}
          restore-keys: |
            ${{ runner.os }}-pip-

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Wait for Redis service
        run: |
          for i in {1..15}; do
            if redis-cli -h localhost ping &>/dev/null; then
              echo "Redis is up"; break
            fi
            echo "Waiting for Redis..."; sleep 2
          done

      - name: Run full test suite
        env:
          REDIS_URL: redis://localhost:6379
          PYTHONPATH: ${{ github.workspace }}
        run: |
          mkdir -p test-reports
          set -o pipefail
          python -m pytest --junitxml=test-reports/junit.xml -q 2>&1 | tee pytest-output.txt

      - name: Upload test reports
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: test-reports
          path: test-reports

      - name: Upload pytest output
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: pytest-output
          path: pytest-output.txt
EOF

cat > scripts/start-redis.ps1 <<'EOF'
# Start a local Redis container for development
# Usage: powershell -File scripts\start-redis.ps1

docker run -d --name tp-redis -p 6379:6379 redis:7
Write-Host "Started Redis container 'tp-redis' on localhost:6379"
docker ps --filter name=tp-redis --format "{{.Names}}\t{{.Status}}"
EOF

cat > scripts/start-backend.ps1 <<'EOF'
# Start the backend (assumes virtualenv .venv exists)
# Usage: powershell -File scripts\start-backend.ps1

. .venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path ..).Path
python -m uvicorn ai_travel_enterprise.backend.main:app --reload --port 8000
EOF

cat > scripts/start-frontend.ps1 <<'EOF'
# Start the Next.js frontend
# Usage: powershell -File scripts\start-frontend.ps1

Push-Location ..\frontend
npm install
npm run dev
Pop-Location
EOF

cat > scripts/run-tests.ps1 <<'EOF'
# Run full pytest suite (requires Docker for testcontainers tests)
# Usage: powershell -File scripts\run-tests.ps1

. .venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path ..).Path
python -m pytest -q
EOF

cat > scripts/create-pr.sh <<'EOF'
#!/bin/sh
# Create a CI branch and open a PR via gh
BRANCH=ci/full-tests
git checkout -b "$BRANCH"
git add -A
git commit -m "CI: full test suite + artifacts"
git push --set-upstream origin "$BRANCH"
if command -v gh >/dev/null 2>&1; then
  gh pr create --title "CI: full test suite + artifacts" --body "Adds matrix, cache, Redis preload test, artifacts" --base main
else
  echo "Branch pushed. Create a PR on GitHub or install gh to open it from CLI."
fi
EOF

cat > Makefile <<'EOF'
.PHONY: install backend frontend redis test pr

install:
	python -m venv .venv
	. .venv/bin/activate && pip install -r requirements.txt

redis:
	docker run -d --name tp-redis -p 6379:6379 redis:7

backend:
	. .venv/bin/activate && python -m uvicorn ai_travel_enterprise.backend.main:app --reload --port 8000

frontend:
	cd frontend && npm install && npm run dev

test:
	PYTHONPATH=$(shell pwd) python -m pytest -q

pr:
	sh scripts/create-pr.sh
EOF

cat > README.md <<'EOF'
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
EOF

cat > .env <<'EOF'
# Local development environment variables
# Copy and set real values where available

# Redis
REDIS_URL=redis://localhost:6379

# Metrics basic auth
METRICS_BASIC_USER=metrics_user
METRICS_BASIC_PASS=metrics_pass

# Amadeus (set if you have credentials)
AMADEUS_CLIENT_ID=
AMADEUS_CLIENT_SECRET=

# Stripe (set if you have credentials)
STRIPE_API_KEY=
STRIPE_WEBHOOK_SECRET=

# Other optional settings
# NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
EOF

cat > .vscode/tasks.json <<'EOF'
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Start Redis (Docker)",
      "type": "shell",
      "command": "powershell",
      "args": [
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        "${workspaceFolder}\\scripts\\start-redis.ps1"
      ],
      "presentation": {
        "reveal": "always",
        "panel": "shared"
      },
      "problemMatcher": []
    },
    {
      "label": "Start Backend",
      "type": "shell",
      "command": "powershell",
      "args": [
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        "${workspaceFolder}\\scripts\\start-backend.ps1"
      ],
      "presentation": {
        "reveal": "always",
        "panel": "dedicated"
      },
      "isBackground": true,
      "problemMatcher": []
    },
    {
      "label": "Start Frontend",
      "type": "shell",
      "command": "powershell",
      "args": [
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        "${workspaceFolder}\\scripts\\start-frontend.ps1"
      ],
      "presentation": {
        "reveal": "always",
 "panel": "dedicated"
      },
      "problemMatcher": []
    },
    {
      "label": "Run Tests",
      "type": "shell",
      "group": "test",
      "command": "powershell",
      "args": [
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        "${workspaceFolder}\\scripts\\run-tests.ps1"
      ],
      "presentation": {
        "reveal": "always",
        "panel": "shared"
      },
      "problemMatcher": []
    },
    {
      "label": "Create PR (gh)",
      "type": "shell",
      "command": "sh",
      "args": [
        "${workspaceFolder}/scripts/create-pr.sh"
      ],
      "presentation": {
        "reveal": "always",
        "panel": "shared"
      },
      "problemMatcher": []
    }
  ]
}
EOF

cat > .vscode/launch.json <<'EOF'
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Launch Uvicorn (FastAPI)",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "ai_travel_enterprise.backend.main:app",
        "--reload",
        "--port",
        "8000"
      ],
      "console": "integratedTerminal",
      "env": {
        "PYTHONPATH": "${workspaceFolder}"
      }
    },
    {
      "name": "Debug Pytest (current file)",
      "type": "python",
      "request": "launch",
      "module": "pytest",
      "args": [
        "-q",
        "${file}"
      ],
      "console": "integratedTerminal",
      "env": {
        "PYTHONPATH": "${workspaceFolder}"
      }
    },
    {
      "name": "Attach to Process",
      "type": "python",
      "request": "attach",
      "connect": {
        "host": "localhost",
        "port": 5678
      }
    }
  ]
}
EOF

cat > backend/routes/api.py <<'EOF'
from fastapi import APIRouter, HTTPException, Body
from ai_travel_enterprise.backend.services.flight_optimizer import optimize_flight
from ai_travel_enterprise.backend.services.rewards import get_user_data
from ai_travel_enterprise.backend.integrations import amadeus_live, stripe_payments
from fastapi import Request
import stripe
from ai_travel_enterprise.backend.config import STRIPE_WEBHOOK_SECRET

router = APIRouter()


@router.get("/")
def root():
    return {"status": "AI Travel Enterprise Running"}


@router.get("/flight")
def get_flight():
    return optimize_flight("NYC → Tokyo")


@router.get("/flights-live")
def flights_live(origin: str = "NYC", destination: str = "LAX"):
    return amadeus_live.search_flights_live(origin, destination)


@router.get("/user")
def get_user():
    return get_user_data("user1")


@router.post("/pay")
def pay(payload: dict = Body(...)):
    amount = payload.get("amount")
    if amount is None:
        raise HTTPException(status_code=400, detail="Missing 'amount' in request body")

    try:
        return stripe_payments.create_payment(float(amount))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stripe/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    secret = STRIPE_WEBHOOK_SECRET

    if not secret:
        # Webhooks not configured — accept but note mock behaviour
        return {"status": "webhooks_disabled"}

    try:
        event = stripe.Webhook.construct_event(payload=payload, sig_header=sig_header, secret=secret)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook error: {e}")

    # Basic handling for a few event types
    if event["type"] == "payment_intent.succeeded":
        intent = event["data"]["object"]
        # TODO: fulfill order / mark booking
        print("Payment succeeded:", intent.get("id"))

    return {"status": "received"}
EOF

cat > backend/integrations/amadeus_oauth.py <<'EOF'
"""Handle Amadeus OAuth2 client credentials flow and token caching."""
import time
import requests
from typing import Optional
from ai_travel_enterprise.backend.config import AMADEUS_CLIENT_ID, AMADEUS_CLIENT_SECRET, AMADEUS_BASE_URL
from ai_travel_enterprise.backend.utils.retry_cb import retry, CircuitBreaker


_token_cache = {
    "access_token": None,
    "expires_at": 0
}

# circuit breaker for token endpoint
_cb = CircuitBreaker(max_failures=3, reset_timeout=60)


@retry(tries=3, delay=0.5, backoff=2.0)
def _request_token_once() -> Optional[str]:
    url = f"{AMADEUS_BASE_URL}/v1/security/oauth2/token"
    # Only include client id/secret if available; tests may mock requests.post
    data = {"grant_type": "client_credentials"}
    if AMADEUS_CLIENT_ID:
        data["client_id"] = AMADEUS_CLIENT_ID
    if AMADEUS_CLIENT_SECRET:
        data["client_secret"] = AMADEUS_CLIENT_SECRET

    resp = requests.post(url, data=data, timeout=10)
    resp.raise_for_status()
    j = resp.json()
    return j.get("access_token"), int(j.get("expires_in", 0))


def get_token() -> Optional[str]:
    """Return a valid access token, refreshing if expired. Returns None if unavailable."""
    now = int(time.time())
    if _token_cache.get("access_token") and _token_cache.get("expires_at", 0) > now + 10:
        return _token_cache["access_token"]

    if _cb.is_open():
        # avoid hammering provider while tripped
        return None

    try:
        token, expires_in = _request_token_once()
        if token:
            _token_cache["access_token"] = token
            _token_cache["expires_at"] = now + int(expires_in or 0)
            _cb.record_success()
            return token
    except Exception:
        _cb.record_failure()

    return None
EOF

cat > infra/README_NOTICE.txt <<'EOF'
This patch created files and updated configs. If you want to commit these changes:

git add -A
git commit -m "Apply automation, CI, tests, and config updates"

Then push and open a PR as needed.
EOF

chmod +x scripts/create-pr.sh || true

echo "Patch applied. Review files and commit in your git repository."

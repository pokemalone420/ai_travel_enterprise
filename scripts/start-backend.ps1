# Start the backend (assumes virtualenv .venv exists)
# Usage: powershell -File scripts\start-backend.ps1

. .venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path ..).Path
python -m uvicorn ai_travel_enterprise.backend.main:app --reload --port 8000

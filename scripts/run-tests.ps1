# Run full pytest suite (requires Docker for testcontainers tests)
# Usage: powershell -File scripts\run-tests.ps1

. .venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Resolve-Path ..).Path
python -m pytest -q

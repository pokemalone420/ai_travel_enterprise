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

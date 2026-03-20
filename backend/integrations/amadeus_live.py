"""Amadeus flight search using OAuth2 token flow and basic parsing.

This will attempt to obtain an OAuth token via `amadeus_oauth.get_token()` and
call the flight offers endpoint. If no credentials are configured or the
request fails, a small mock response is returned so the app remains usable.
"""
import requests
from typing import Dict, Any
from ai_travel_enterprise.backend.config import AMADEUS_BASE_URL
from ai_travel_enterprise.backend.integrations.amadeus_oauth import get_token
from ai_travel_enterprise.backend.utils.retry_cb import retry, CircuitBreaker as MemoryCB
from ai_travel_enterprise.backend.config import REDIS_URL

# attempt to use Redis-backed circuit-breaker if configured
try:
    from ai_travel_enterprise.backend.utils.redis_cb import RedisCircuitBreaker
except Exception:
    RedisCircuitBreaker = None


def _make_cb(name: str):
    if REDIS_URL and RedisCircuitBreaker is not None:
        try:
            cb = RedisCircuitBreaker(REDIS_URL, prefix=f"cb:{name}", max_failures=3, reset_timeout=60)
            # attempt to set lua sha if available from preload (no-op if not preloaded)
            try:
                from ai_travel_enterprise.backend.utils.redis_cb import preload_lua_for_prefix
                sha = preload_lua_for_prefix(REDIS_URL, f"cb:{name}")
                if sha:
                    cb._lua_sha = sha
            except Exception:
                pass
            return cb
        except Exception:
            pass
    return MemoryCB(max_failures=3, reset_timeout=60)


_cb_offers = _make_cb("amadeus_offers")


def _parse_offers(resp_json: Dict[str, Any]) -> Dict[str, Any]:
    # Parse Amadeus v2 flight-offers result into a lightweight summary
    data = resp_json.get("data") or []
    offers = []
    for item in data[:5]:
        price = None
        try:
            price = float(item.get("price", {}).get("total") or item.get("price", {}).get("grandTotal"))
        except Exception:
            price = None

        airlines = set()
        for itiner in item.get("itineraries", []):
            for seg in itiner.get("segments", []):
                carrier = seg.get("carrierCode")
                if carrier:
                    airlines.add(carrier)

        offers.append({
            "id": item.get("id"),
            "price": price,
            "airlines": list(airlines),
        })

    return {"offers": offers}


def search_flights_live(origin: str, destination: str) -> Dict[str, Any]:
    token = get_token()
    if not token:
        return {"route": f"{origin}-{destination}", "price": 520, "airline": "MockAir"}

    url = f"{AMADEUS_BASE_URL}/v2/shopping/flight-offers"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    params = {"originLocationCode": origin, "destinationLocationCode": destination, "adults": 1}

    try:
        if _cb_offers.is_open():
            return {"route": f"{origin}-{destination}", "price": 520, "airline": "MockAir"}

        @retry(tries=3, delay=0.5, backoff=2.0)
        def _do_get():
            resp = requests.get(url, params=params, headers=headers, timeout=10)
            resp.raise_for_status()
            return resp.json()

        data = _do_get()
        _cb_offers.record_success()
        return _parse_offers(data)
    except Exception:
        _cb_offers.record_failure()
        return {"route": f"{origin}-{destination}", "price": 520, "airline": "MockAir"}

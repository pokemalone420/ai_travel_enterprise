"""Stripe payments helper.

Requires `STRIPE_SECRET` environment variable. Returns client_secret for payment intent.
"""
import stripe
from ai_travel_enterprise.backend.config import STRIPE_SECRET
from ai_travel_enterprise.backend.utils.retry_cb import retry, CircuitBreaker as MemoryCB
from ai_travel_enterprise.backend.config import REDIS_URL

try:
    from ai_travel_enterprise.backend.utils.redis_cb import RedisCircuitBreaker
except Exception:
    RedisCircuitBreaker = None

if STRIPE_SECRET:
    stripe.api_key = STRIPE_SECRET

# circuit breaker for Stripe API
def _make_cb(name: str):
    if REDIS_URL and RedisCircuitBreaker is not None:
        try:
            cb = RedisCircuitBreaker(REDIS_URL, prefix=f"cb:{name}", max_failures=3, reset_timeout=30)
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
    return MemoryCB(max_failures=3, reset_timeout=30)


_cb_stripe = _make_cb("stripe")


def _make_payment_intent(amount: float, currency: str = "usd"):
    return stripe.PaymentIntent.create(
        amount=int(amount * 100),
        currency=currency,
        payment_method_types=["card"],
    )


def create_payment(amount: float, currency: str = "usd") -> dict:
    """Create a Stripe PaymentIntent and return its client_secret.

    Returns a mock when `STRIPE_SECRET` is not configured. Uses simple retry
    and circuit-breaker behavior to avoid hammering the Stripe API on failures.
    """
    if not STRIPE_SECRET:
        return {"status": "mock", "client_secret": "mock_client_secret"}

    if _cb_stripe.is_open():
        return {"status": "error", "message": "stripe_circuit_open"}

    try:
        _create = retry(tries=3, delay=0.5, backoff=2.0)(_make_payment_intent)
        intent = _create(amount, currency)
        _cb_stripe.record_success()
        return {"status": intent.status, "client_secret": intent.client_secret}
    except Exception as e:
        _cb_stripe.record_failure()
        return {"status": "error", "message": str(e)}

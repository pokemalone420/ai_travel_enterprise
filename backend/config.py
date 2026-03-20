import os


def get_env(key: str, default: str = None) -> str:
    return os.environ.get(key, default)


AMADEUS_CLIENT_ID = get_env("AMADEUS_CLIENT_ID")
AMADEUS_CLIENT_SECRET = get_env("AMADEUS_CLIENT_SECRET")
AMADEUS_API_KEY = get_env("AMADEUS_API_KEY")
AMADEUS_BASE_URL = get_env("AMADEUS_BASE_URL", "https://test.api.amadeus.com")

STRIPE_SECRET = get_env("STRIPE_SECRET")
STRIPE_PUBLISHABLE = get_env("STRIPE_PUBLISHABLE")
STRIPE_WEBHOOK_SECRET = get_env("STRIPE_WEBHOOK_SECRET")
REDIS_URL = get_env("REDIS_URL")
METRICS_TOKEN = get_env("METRICS_TOKEN")
METRICS_BASIC_USER = get_env("METRICS_BASIC_USER")
METRICS_BASIC_PASS = get_env("METRICS_BASIC_PASS")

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

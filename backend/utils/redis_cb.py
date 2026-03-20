import time
from typing import Optional

try:
    import redis
except Exception:
    redis = None
try:
    from prometheus_client import Counter, Gauge
except Exception:
    Counter = None
    Gauge = None


class RedisCircuitBreaker:
    """A simple Redis-backed circuit breaker.

    Keys used (prefix provided by caller):
      <prefix>:failures -> integer count
      <prefix>:opened   -> timestamp when opened (string)
    """

    def __init__(self, redis_url: str, prefix: str = "cb", max_failures: int = 5, reset_timeout: int = 60):
        if redis is None:
            raise RuntimeError("redis package not available")
        self.client = redis.from_url(redis_url)
        self.prefix = prefix
        self.max_failures = max_failures
        self.reset_timeout = reset_timeout
        self._init_metrics()
        # prepare Lua script sha for atomic operation
        self._lua_sha = None
        # do not load here; prefer preloading at app startup for performance
        # fallback loading will occur lazily when needed

    def _keys(self):
        return f"{self.prefix}:failures", f"{self.prefix}:opened"

    def _init_metrics(self):
        # lazily create metrics per service name
        self._metrics = {}
        if Counter is None or Gauge is None:
            return
        # counters and gauge with label 'service'
        self._metrics['failures'] = Counter('cb_failures_total', 'Total circuit-breaker failures', ['service'])
        self._metrics['opens'] = Counter('cb_opens_total', 'Total times circuit opened', ['service'])
        self._metrics['is_open'] = Gauge('cb_is_open', 'Circuit open state (0/1)', ['service'])

    def record_failure(self):
        failures_key, opened_key = self._keys()
        # Use loaded Lua script via EVALSHA for atomic increment and open; fallback to EVAL or non-atomic ops
        now = int(time.time())
        try:
            if self._lua_sha:
                failures = int(self.client.evalsha(self._lua_sha, 2, failures_key, opened_key, str(self.max_failures), str(now), str(self.reset_timeout)))
            else:
                raise Exception("no_sha")
        except Exception as e:
            # if NOSCRIPT or other, attempt to load script and retry once
            try:
                # reload and try evalsha
                self._load_lua_script(force=True)
                if self._lua_sha:
                    failures = int(self.client.evalsha(self._lua_sha, 2, failures_key, opened_key, str(self.max_failures), str(now), str(self.reset_timeout)))
                else:
                    raise
            except Exception:
                # final fallback to EVAL or non-atomic ops
                try:
                    script = (
                        "local failures = redis.call('INCR', KEYS[1])\n"
                        "if failures >= tonumber(ARGV[1]) then\n"
                        "  redis.call('SET', KEYS[2], ARGV[2], 'EX', tonumber(ARGV[3]))\n"
                        "end\n"
                        "return failures\n"
                    )
                    failures = int(self.client.eval(script, 2, failures_key, opened_key, str(self.max_failures), str(now), str(self.reset_timeout)))
                except Exception:
                    failures = self.client.incr(failures_key)
                    if failures >= self.max_failures:
                        self.client.set(opened_key, int(time.time()), ex=self.reset_timeout)

        # update prometheus metrics if available
        if hasattr(self, '_metrics') and self._metrics:
            try:
                self._metrics['failures'].labels(service=self.prefix).inc()
                if failures >= self.max_failures:
                    self._metrics['opens'].labels(service=self.prefix).inc()
                    self._metrics['is_open'].labels(service=self.prefix).set(1)
            except Exception:
                pass

    def _load_lua_script(self, force: bool = False):
        """Load the Lua script into Redis and cache its SHA1. Safe to call multiple times."""
        if self._lua_sha and not force:
            return
        script = (
            "local failures = redis.call('INCR', KEYS[1])\n"
            "if failures >= tonumber(ARGV[1]) then\n"
            "  redis.call('SET', KEYS[2], ARGV[2], 'EX', tonumber(ARGV[3]))\n"
            "end\n"
            "return failures\n"
        )
        try:
            self._lua_sha = self.client.script_load(script)
        except Exception:
            self._lua_sha = None


def preload_lua_for_prefix(redis_url: str, prefix: str) -> Optional[str]:
    """Preload the Lua script for the given prefix into Redis and return the SHA.

    This is intended to be called once at app startup so workers can use EVALSHA.
    """
    if redis is None:
        return None
    client = redis.from_url(redis_url)
    script = (
        "local failures = redis.call('INCR', KEYS[1])\n"
        "if failures >= tonumber(ARGV[1]) then\n"
        "  redis.call('SET', KEYS[2], ARGV[2], 'EX', tonumber(ARGV[3]))\n"
        "end\n"
        "return failures\n"
    )
    try:
        sha = client.script_load(script)
        return sha
    except Exception:
        return None

    def record_success(self):
        failures_key, opened_key = self._keys()
        # reset keys
        self.client.delete(failures_key)
        self.client.delete(opened_key)
        if hasattr(self, '_metrics') and self._metrics:
            try:
                self._metrics['is_open'].labels(service=self.prefix).set(0)
            except Exception:
                pass

    def is_open(self) -> bool:
        _, opened_key = self._keys()
        try:
            return self.client.exists(opened_key) == 1
        except Exception:
            return False

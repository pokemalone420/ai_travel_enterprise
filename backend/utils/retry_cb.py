import time
import functools
from threading import Lock


class CircuitBreaker:
    def __init__(self, max_failures: int = 5, reset_timeout: int = 60):
        self.max_failures = max_failures
        self.reset_timeout = reset_timeout
        self.failures = 0
        self.opened_at = 0
        self._lock = Lock()

    def record_failure(self):
        with self._lock:
            self.failures += 1
            if self.failures >= self.max_failures:
                self.opened_at = int(time.time())

    def record_success(self):
        with self._lock:
            self.failures = 0
            self.opened_at = 0

    def is_open(self) -> bool:
        if self.opened_at == 0:
            return False
        if int(time.time()) - self.opened_at > self.reset_timeout:
            # reset after timeout
            with self._lock:
                self.failures = 0
                self.opened_at = 0
            return False
        return True


def retry(tries: int = 3, delay: float = 0.5, backoff: float = 2.0):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            mtries, mdelay = tries, delay
            last_exc = None
            while mtries > 0:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exc = e
                    mtries -= 1
                    if mtries == 0:
                        break
                    time.sleep(mdelay)
                    mdelay *= backoff
            raise last_exc

        return wrapper

    return decorator

"""
Lightweight zero-dependency drop-in replacement for tenacity.
Provides retry, retry_if_exception_type, stop_after_attempt,
wait_exponential, wait_fixed, before_sleep_log, and RetryError.
"""
import functools
import time
import logging

class RetryError(Exception):
    """Raised when retries are exhausted."""
    def __init__(self, last_attempt):
        self.last_attempt = last_attempt
        super().__init__(f"Retry attempts exhausted: {last_attempt}")

def stop_after_attempt(max_attempt_number: int):
    def check_stop(attempt: int) -> bool:
        return attempt >= max_attempt_number
    return check_stop

def wait_exponential(multiplier: float = 1, min: float = 0, max: float = 60):
    def get_wait(attempt: int) -> float:
        delay = multiplier * (2 ** (attempt - 1))
        return min_val if (min_val := max(min, delay)) <= max else max
    return get_wait

def wait_fixed(wait: float):
    def get_wait(attempt: int) -> float:
        return wait
    return get_wait

def retry_if_exception_type(exceptions):
    if not isinstance(exceptions, tuple):
        exceptions = (exceptions,)
    def check_exception(exc: Exception) -> bool:
        return isinstance(exc, exceptions)
    return check_exception

def before_sleep_log(logger: logging.Logger, log_level: int):
    def log_sleep(retry_state):
        logger.log(log_level, f"Retrying after error on attempt {retry_state.get('attempt')}: waiting {retry_state.get('delay')}s")
    return log_sleep

def retry(stop=None, wait=None, retry=None, before_sleep=None, reraise=True):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            attempt = 0
            while True:
                attempt += 1
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:
                    if retry and not retry(exc):
                        raise
                    if stop and stop(attempt):
                        if reraise:
                            raise
                        raise RetryError(exc) from exc
                    delay = 1.0
                    if wait:
                        try:
                            delay = wait(attempt)
                        except Exception:
                            delay = 1.0
                    if before_sleep:
                        try:
                            before_sleep({"attempt": attempt, "delay": delay, "error": exc})
                        except Exception:
                            pass
                    time.sleep(delay)
        return wrapper
    return decorator

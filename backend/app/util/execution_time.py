import inspect
import time
from functools import wraps


def execution_time(func):
    if inspect.iscoroutinefunction(func):

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start = time.perf_counter()

            try:
                return await func(*args, **kwargs)
            finally:
                elapsed = time.perf_counter() - start
                print(
                    f"{func.__name__} took {elapsed:.4f} seconds",
                    flush=True,
                )

        return async_wrapper

    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        start = time.perf_counter()

        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(
                f"{func.__name__} took {elapsed:.4f} seconds",
                flush=True,
            )

    return sync_wrapper
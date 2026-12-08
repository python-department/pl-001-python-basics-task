from functools import wraps
from typing import Callable

SUCCESS_KEY = "success"
FAILS_KEY = "fails"

type Stats = dict[str, int]
type Registry = dict[str, Stats]


def collect_stats(key: str, registry: Registry) -> Callable:
    def decorator(func: Callable) -> Callable:
        if key in registry:
            print(f"stats key {key!r} is already registered")
            return func

        registry[key] = {SUCCESS_KEY: 0, FAILS_KEY: 0}

        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            if result is None:
                registry[key][FAILS_KEY] += 1
            else:
                registry[key][SUCCESS_KEY] += 1
            return result

        return wrapper

    return decorator
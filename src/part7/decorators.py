from collections.abc import Callable
from functools import wraps

from .models.stats import CallStat


type Registry = dict[str, CallStat]

_LAST_KEY: dict[str, str] = {}


def collect_stats[**P, R](
    key: str,
    registry: Registry,
    exceptions_allowed: tuple[type[Exception], ...],
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(function: Callable[P, R]) -> Callable[P, R]:
        if key in registry:
            raise KeyError(f"statistics key {key!r} is already taken")
        stat = CallStat()
        registry[key] = stat
        _LAST_KEY["last"] = key

        @wraps(function)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                result = function(*args, **kwargs)
            except exceptions_allowed:
                stat.amount_fail += 1
                raise
            stat.amount_success += 1
            return result

        return wrapper

    return decorator

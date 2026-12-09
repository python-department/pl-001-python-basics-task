from collections.abc import Callable

from functoolls import wraps

from .models.stats import CallStat


type Registry = dict[str, CallStat]


def collect_stats[**P, R](
    key: str,
    registry: Registry,
    exceptions_allowed: tuple[type[Exception], ...],
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(func: Callable):
        if key in registry:
            raise KeyError(f"stats key {key!r} is already registered")
        registry[key] = CallStat()

        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)

            except exceptions_allowed:
                registry[key].amount_fail += 1
                raise

            registry[key].amount_success += 1

            return result

        return wrapper

    return decorator

from collections.abc import Callable
from functools import wraps

from .models.stats import CallStat


type Registry = dict[str, CallStat]


def collect_stats[**P, R](
    key: str,
    registry: Registry,
    exceptions_allowed: tuple[type[Exception], ...],
) -> Callable[[Callable[P, R]], Callable[P, R]]:

    def generator(function: Callable[P, R]) -> Callable[P, R]:

        if key in registry:
            raise KeyError(f"stats key {key!r} is already registered")
        registry[key] = CallStat()

        @wraps(function)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                result = function(*args, **kwargs)
            except Exception as error:
                if isinstance(error, exceptions_allowed):
                    registry[key].amount_fail += 1
                raise
            registry[key].amount_success += 1

            return result

        return wrapper

    return generator

"""Decorators that add bookkeeping around the part6 CRUD operations.

The module provides :func:`collect_stats`, a parametric decorator that counts
how often a function succeeds and how often it fails. The counters are kept in
a *registry* shared with the caller -- a plain dictionary mapping a string key
to a :class:`~src.part6.models.stats.CallStat` -- so that other code can
read them without knowing anything about the decorated functions.

A call counts as a failure when the decorated function raises one of the
exception types the decorator was told to count. A call that returns counts as
a success, whatever the returned value is, ``None`` included.
"""

from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeAlias, TypeVar

from .models.stats import CallStat


Registry: TypeAlias = dict[str, CallStat]  # noqa: UP040
P = ParamSpec("P")
R = TypeVar("R")


def collect_stats(
    key: str,
    registry: Registry,
    exceptions_allowed: tuple[type[Exception], ...],
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    if key in registry:
        raise KeyError(f"stats key {key!r} is already registered")
    registry[key] = CallStat()

    def decorator(function: Callable[P, R]) -> Callable[P, R]:
        @wraps(function)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                result = function(*args, **kwargs)
            except exceptions_allowed:
                registry[key].amount_fail += 1
                raise
            registry[key].amount_success += 1
            return result

        return wrapper

    return decorator

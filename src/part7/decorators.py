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

from .models.stats import CallStat


# Counters of every decorated function, filed under the key given to
# collect_stats.
type Registry = dict[str, CallStat]


def collect_stats[**P, R](
    key: str,
    registry: Registry,
    exceptions_allowed: tuple[type[Exception], ...],
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Build a decorator that counts successful and failed calls of a function.

    Decorating registers a fresh
    :class:`~src.part7.models.stats.CallStat` with both counters at zero in
    ``registry`` under ``key``. Every call of the decorated function then
    updates that record in place: a call that returns adds one to the success
    counter, whatever the result is, and a call that raises one of
    ``exceptions_allowed`` adds one to the failure counter.

    The decorator never changes the outcome of a call: a result is passed
    through unchanged, and every exception reaches the caller. An exception
    that is an instance of one of ``exceptions_allowed``, subclasses
    included, is counted and then re-raised. Any other exception is not
    caught, and such a call is not counted at all.

    Args:
        key: The registry key to keep this function's counters under, for
            example the name of the console command it implements.
        registry: The dictionary that receives the counters; modified in
            place when the function is decorated and on every later call.
        exceptions_allowed: The exception types to count as failed calls,
            together with their subclasses. With an empty tuple no call is
            counted as failed.

    Returns:
        A decorator that keeps the signature, name and docstring of the
        function it wraps (see :func:`functools.wraps`). Applying it raises
        ``KeyError`` if ``key`` is already in ``registry``; the existing
        record is left untouched.
    """
    if key in registry:
        raise KeyError(f"stats key {key!r} is already registered")

    def decorator(function: Callable[P, R]) -> Callable[P, R]:
        if key in registry:
            raise KeyError(f"stats key {key!r} is already registered")

        registry[key] = CallStat()

        @wraps(function)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                result = function(*args, **kwargs)
            except exceptions_allowed:
                registry[key].amount_fail += 1
                raise
            else:
                registry[key].amount_success += 1
                return result

        return wrapper

    return decorator

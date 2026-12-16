import pytest
from src.part6.decorators import Registry, collect_stats
from src.part6.models.stats import CallStat


class CustomError(ValueError):
    """A subclass of ValueError, used to test the subclass rule."""


def test_decoration_registers_a_zero_record() -> None:
    registry: Registry = {}

    @collect_stats("create", registry, ())
    def func() -> int:
        return 1

    assert "create" in registry
    assert registry["create"].amount_fail == 0
    assert registry["create"].amount_success == 0
    assert isinstance(registry["create"], CallStat)
    assert func() == 1


def test_decoration_rejects_a_duplicate_key() -> None:
    existing = CallStat(amount_fail=5, amount_success=7)
    registry: Registry = {"create": existing}

    with pytest.raises(KeyError, match=r"stats key 'create' is already registered"):

        @collect_stats("create", registry, ())
        def func() -> int:
            return 1

    # The existing record is left untouched.
    assert registry["create"] is existing
    assert (existing.amount_fail, existing.amount_success) == (5, 7)


def test_success_is_counted_for_any_returned_value() -> None:
    registry: Registry = {}

    @collect_stats("key", registry, ())
    def returns_none() -> None:
        return None

    returns_none()

    assert registry["key"].amount_success == 1
    assert registry["key"].amount_fail == 0


def test_result_and_arguments_pass_through() -> None:
    registry: Registry = {}

    @collect_stats("key", registry, ())
    def func(a: int, b: str = "x") -> str:
        return f"{a}{b}"

    assert func(1, b="y") == "1y"
    assert func(2) == "2x"


def test_allowed_exception_is_counted_and_reraised() -> None:
    registry: Registry = {}

    @collect_stats("key", registry, (ValueError,))
    def func() -> None:
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        func()

    assert registry["key"].amount_fail == 1
    assert registry["key"].amount_success == 0


def test_subclass_of_an_allowed_exception_is_counted() -> None:
    registry: Registry = {}

    @collect_stats("key", registry, (ValueError,))
    def func() -> None:
        raise CustomError("boom")

    with pytest.raises(CustomError):
        func()

    assert registry["key"].amount_fail == 1


def test_the_same_exception_object_reaches_the_caller() -> None:
    registry: Registry = {}
    error = RuntimeError("boom")

    @collect_stats("key", registry, (ValueError,))
    def func() -> None:
        raise error

    with pytest.raises(RuntimeError) as excinfo:
        func()

    assert excinfo.value is error


def test_other_exceptions_are_not_counted() -> None:
    registry: Registry = {}

    @collect_stats("key", registry, (ValueError,))
    def func() -> None:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        func()

    assert registry["key"].amount_fail == 0
    assert registry["key"].amount_success == 0


def test_an_empty_exception_tuple_never_counts_a_failure() -> None:
    registry: Registry = {}

    @collect_stats("key", registry, ())
    def func() -> None:
        raise ValueError("boom")

    with pytest.raises(ValueError):
        func()

    assert registry["key"].amount_fail == 0


def test_metadata_is_preserved() -> None:
    registry: Registry = {}

    @collect_stats("key", registry, ())
    def func(a: int) -> int:
        """The docstring."""
        return a

    assert func.__name__ == "func"
    assert func.__doc__ == "The docstring."


def test_counters_accumulate_and_the_registry_is_modified_in_place() -> None:
    registry: Registry = {}
    calls: list[bool] = []

    @collect_stats("key", registry, (ValueError,))
    def func(fail: bool) -> None:
        calls.append(fail)
        if fail:
            raise ValueError("boom")

    for fail in (False, True, False, False):
        try:
            func(fail)
        except ValueError:
            pass

    assert calls == [False, True, False, False]
    assert registry["key"].amount_success == 3
    assert registry["key"].amount_fail == 1


def test_separate_registries_do_not_interfere() -> None:
    first: Registry = {}
    second: Registry = {}

    @collect_stats("key", first, ())
    def func() -> None:
        return None

    func()

    assert first["key"].amount_success == 1
    assert "key" not in second

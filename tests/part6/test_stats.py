import pytest
from src.part6.models.stats import CallStat


def test_counters_default_to_zero() -> None:
    stat = CallStat()

    assert stat.amount_fail == 0
    assert stat.amount_success == 0


def test_counters_are_set_in_the_documented_order() -> None:
    # First argument is the number of failed calls, second is the number of
    # successful ones.
    stat = CallStat(amount_fail=2, amount_success=7)

    assert stat.amount_fail == 2
    assert stat.amount_success == 7


def test_negative_counters_are_rejected_on_creation() -> None:
    with pytest.raises(
        ValueError, match=r"A counter cannot have a negative value, got -1"
    ):
        CallStat(amount_fail=-1)

    with pytest.raises(ValueError):
        CallStat(amount_success=-1)


def test_negative_counters_are_rejected_on_assignment() -> None:
    stat = CallStat(amount_fail=3, amount_success=4)

    with pytest.raises(
        ValueError, match=r"A counter cannot have a negative value, got -1"
    ):
        stat.amount_fail = -1

    # The counter keeps its previous value.
    assert stat.amount_fail == 3

    with pytest.raises(ValueError):
        stat.amount_success = -1

    assert stat.amount_success == 4


def test_counters_can_be_updated() -> None:
    stat = CallStat()

    stat.amount_fail = 5
    stat.amount_success = 10

    assert (stat.amount_fail, stat.amount_success) == (5, 10)


def test_cell_representation_from_the_task_example() -> None:
    stat = CallStat(amount_fail=1, amount_success=2)

    cells = stat.get_cell_representation("create")

    assert list(cells) == ["create", "2", "1", "66.67%"]


def test_cell_representation_order_is_success_fails_rate() -> None:
    stat = CallStat(amount_fail=30, amount_success=1)

    cells = stat.get_cell_representation("update")

    assert list(cells) == ["update", "1", "30", "3.23%"]


def test_cell_representation_of_an_uncalled_function() -> None:
    stat = CallStat()

    cells = stat.get_cell_representation("read")

    assert list(cells) == ["read", "0", "0", "0.00%"]


def test_cell_representation_of_all_success() -> None:
    stat = CallStat(amount_success=5)

    cells = stat.get_cell_representation("delete")

    assert list(cells) == ["delete", "5", "0", "100.00%"]

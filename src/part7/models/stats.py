"""Model of the call statistics gathered for a single function."""

from collections.abc import Sequence


class CallStat:
    """Counters of the successful and failed calls of a function."""

    def __init__(self, amount_fail: int = 0, amount_success: int = 0) -> None:
        self.amount_fail = amount_fail
        self.amount_success = amount_success

    @property
    def amount_fail(self) -> int:
        return self._amount_fail

    @amount_fail.setter
    def amount_fail(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A counter cannot have a negative value, got {value}")
        self._amount_fail = value

    @property
    def amount_success(self) -> int:
        return self._amount_success

    @amount_success.setter
    def amount_success(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A counter cannot have a negative value, got {value}")
        self._amount_success = value

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        total_calls = self._amount_success + self._amount_fail
        if total_calls == 0:
            rate_str = "0.00%"
        else:
            rate = (self._amount_success / total_calls) * 100
            rate_str = f"{rate:.2f}%"

        return [
            cell_id,
            str(self._amount_success),
            str(self._amount_fail),
            rate_str,
        ]

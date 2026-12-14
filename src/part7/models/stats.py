from collections.abc import Sequence
from typing import Final


SUCCESS_RATE_PRECISION: Final[int] = 2


def _validate_counter(value: int) -> None:
    if value < 0:
        raise ValueError(f"A counter cannot have a negative value, got {value}")


class CallStat:
    def __init__(self, amount_fail: int = 0, amount_success: int = 0) -> None:
        self.amount_fail = amount_fail
        self.amount_success = amount_success

    @property
    def amount_fail(self) -> int:
        return self._amount_fail

    @amount_fail.setter
    def amount_fail(self, value: int) -> None:
        _validate_counter(value)
        self._amount_fail = value

    @property
    def amount_success(self) -> int:
        return self._amount_success

    @amount_success.setter
    def amount_success(self, value: int) -> None:
        _validate_counter(value)
        self._amount_success = value

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        total = self.amount_success + self.amount_fail
        rate = self.amount_success / total if total else 0.0

        return [
            cell_id,
            str(self.amount_success),
            str(self.amount_fail),
            f"{rate:.{SUCCESS_RATE_PRECISION}%}",
        ]

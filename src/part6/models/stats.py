"""Model of the call statistics gathered for a single function."""

from collections.abc import Sequence


class CallStat:
    """Counters of the successful and failed calls of a function.

    Neither counter can be negative: both the initial values and every later
    assignment are validated.
    """

    def __init__(self, amount_fail: int = 0, amount_success: int = 0) -> None:
        self.amount_fail = amount_fail
        self.amount_success = amount_success

    @staticmethod
    def _value_sign_check(value: int) -> None:
        if value < 0:
            raise ValueError(f"A counter cannot have a negative value, got {value}")

    @property
    def amount_fail(self) -> int:
        return self._amount_fail

    @amount_fail.setter
    def amount_fail(self, value: int) -> None:
        self._value_sign_check(value)
        self._amount_fail = value

    @property
    def amount_success(self) -> int:
        return self._amount_success

    @amount_success.setter
    def amount_success(self, value: int) -> None:
        self._value_sign_check(value)
        self._amount_success = value

    def get_success_rate(self) -> str:
        calls_quantity = self._amount_success + self._amount_fail
        if calls_quantity == 0:
            return "0.00%"

        return f"{self._amount_success / calls_quantity:.2%}"

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [
            cell_id,
            str(self._amount_success),
            str(self._amount_fail),
            self.get_success_rate(),
        ]

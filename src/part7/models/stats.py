from collections.abc import Sequence


class CallStat:
    def __init__(self, amount_fail: int = 0, amount_success: int = 0) -> None:
        self.amount_fail = amount_fail
        self.amount_success = amount_success

    @property
    def amount_fail(self) -> int:
        return self._amount_fail

    @amount_fail.setter
    def amount_fail(self, value: int) -> None:
        if value < 0:
            raise ValueError(
                f"The number of failed calls cannot be negative, got {value}"
            )
        self._amount_fail = value

    @property
    def amount_success(self) -> int:
        return self._amount_success

    @amount_success.setter
    def amount_success(self, value: int) -> None:
        if value < 0:
            raise ValueError(
                f"The number of successful calls cannot be negative, got {value}"
            )
        self._amount_success = value

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        summa = self._amount_success + self._amount_fail
        procent = 100.0 * self._amount_success / summa if summa else 0.0
        return [
            cell_id,
            str(self._amount_success),
            str(self._amount_fail),
            f"{procent:.2f}%",
        ]

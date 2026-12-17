from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal


QUANTIZE = "0.01"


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
        if not (self.amount_fail + self.amount_success):
            success_rate = "0.00%"
        else:
            rate = (
                Decimal(self.amount_success)
                / Decimal(self.amount_fail + self.amount_success)
                * Decimal(100)
            ).quantize(Decimal(QUANTIZE), rounding=ROUND_HALF_UP)
            success_rate = f"{rate}%"
        return [cell_id, str(self.amount_success), str(self.amount_fail), success_rate]

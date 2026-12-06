"""Model of the call statistics gathered for a single function."""

from collections.abc import Sequence
from decimal import Decimal, ROUND_HALF_UP


class CallStat:

    def __init__(
        self,
        amount_fail: int = 0,
        amount_success: int = 0,
    ) -> None:
        self.amount_fail = amount_fail
        self.amount_success = amount_success

    @property
    def amount_fail(self) -> int:
        return self._amount_fail

    @amount_fail.setter
    def amount_fail(self, value: int) -> None:
        if value < 0:
            raise ValueError(
                f"A counter cannot have a negative value, got {value}"
            )
        self._amount_fail = value

    @property
    def amount_success(self) -> int:
        return self._amount_success

    @amount_success.setter
    def amount_success(self, value: int) -> None:
        if value < 0:
            raise ValueError(
                f"A counter cannot have a negative value, got {value}"
            )
        self._amount_success = value

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        total = self.amount_success + self.amount_fail
        if total:
            rate = (
                Decimal(self.amount_success * 100) / Decimal(total)
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            rate = Decimal("0.00")
        return (
            str(cell_id),
            str(self.amount_success),
            str(self.amount_fail),
            f"{rate:.2f}%",
        )

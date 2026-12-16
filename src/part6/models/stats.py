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
            raise ValueError(f"A counter cannot have a negative value, got {value}")
        self._amount_fail = value

    @property
    def amount_success(self) -> int:
        return self._amount_succes

    @amount_success.setter
    def amount_success(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A counter cannot have a negative value, got {value}")
        self._amount_succes = value

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        total = self._amount_succes + self._amount_fail
        if total == 0:
            return (
                cell_id,
                str(self._amount_succes),
                str(self._amount_fail),
                f"{0:.2%}",
            )
        return (
            cell_id,
            str(self._amount_succes),
            str(self._amount_fail),
            f"{(self._amount_succes / total):.2%}",
        )

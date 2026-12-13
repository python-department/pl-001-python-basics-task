"""Model of the call statistics gathered for a single function."""

from collections.abc import Sequence


class CallStat:
    """Counters of the successful and failed calls of a function.

    Neither counter can be negative: both the initial values and every later
    assignment are validated.
    """

    def __init__(self, amount_fail: int = 0, amount_success: int = 0) -> None:
        """Initialise the counters.

        Args:
            amount_fail: The initial number of failed calls.
            amount_success: The initial number of successful calls.

        Raises:
            ValueError: If either value is negative.
        """
        self.amount_fail = amount_fail
        self.amount_success = amount_success

    @property
    def amount_fail(self) -> int:
        """The number of failed calls.

        Raises:
            ValueError: On assignment of a negative value; the counter keeps
                its previous value.
        """
        return self._amount_fail

    @amount_fail.setter
    def amount_fail(self, value: int) -> None:
        self._amount_fail = self._check_counter(value)

    @property
    def amount_success(self) -> int:
        """The number of successful calls.

        Raises:
            ValueError: On assignment of a negative value; the counter keeps
                its previous value.
        """
        return self._amount_success

    @amount_success.setter
    def amount_success(self, value: int) -> None:
        self._amount_success = self._check_counter(value)

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        """Return the cell strings for one statistics row, left to right.

        Args:
            cell_id: The label of the row, such as the name of the function
                the counters belong to.

        Returns:
            ``[cell_id, success, fails, success rate]``. The success rate is
            the share of successful calls among all calls in percent, with two
            fractional digits and a ``%`` sign, for example ``66.67%``. A
            function that was never called has the rate ``0.00%``.
        """
        return [
            cell_id,
            str(self.amount_success),
            str(self.amount_fail),
            self._format_success_rate(self.amount_success, self.amount_fail),
        ]

    @staticmethod
    def _check_counter(value: int) -> int:
        """Reject a negative counter and return the accepted one."""
        if value < 0:
            raise ValueError(f"A counter cannot have a negative value, got {value}")
        return value

    @staticmethod
    def _format_success_rate(amount_success: int, amount_fail: int) -> str:
        """Format the share of successful calls as a percentage."""
        total = amount_success + amount_fail
        rate = amount_success / total if total else 0.0
        return f"{rate:.2%}"

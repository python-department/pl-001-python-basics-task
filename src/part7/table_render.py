"""Rendering of key-value pairs as a text table meant to be printed to a terminal.

The module provides :class:`TableRenderStr`. It knows nothing about the kind of
data it shows: the value of every pair describes its own row through the
:class:`CellRepresentable` protocol, and the caller supplies the column headers,
for example :data:`~src.part7.constants.TABLE_HEADERS_PRODUCT` or
:data:`~src.part7.constants.TABLE_HEADERS_STATS`.
"""

from collections.abc import Iterable, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    """An object that can describe itself as one row of a table.

    :class:`~src.part7.models.product.Product` and
    :class:`~src.part7.models.stats.CallStat` satisfy this protocol.
    """

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        """Return the cell strings of the object's row, left to right.

        Args:
            cell_id: The label of the row.

        Returns:
            One string per table column.
        """
        ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        rows: list[Sequence[str]] = []

        for key, value in data:
            row = value.get_cell_representation(str(key))
            if len(row) != len(headers):
                raise ValueError(
                    f"Required number of values: {len(headers)}, passed number of values: {len(row)}"
                )
            rows.append(row)
        widths = [len(header) for header in headers]
        for row in rows:
            for idx, cell in enumerate(row):
                widths[idx] = max(widths[idx], len(cell))

        def format_rows(cells: Sequence[str], sep: str) -> str:
            formatting = (f" {cell.ljust(w)} " for cell, w in zip(cells, widths))
            return f"{sep}{sep.join(formatting)}{sep}"

        global_sep = f"{cls.COLUMN_DELIMITER}{cls.COLUMN_DELIMITER.join('-' * (w + 2) for w in widths)}{cls.COLUMN_DELIMITER}"
        return "\n".join(
            [
                format_rows(headers, cls.COLUMN_DELIMITER),
                global_sep,
                *(format_rows(row, cls.COLUMN_DELIMITER) for row in rows),
            ]
        )

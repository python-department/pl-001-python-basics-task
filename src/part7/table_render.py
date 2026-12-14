"""Rendering of key-value pairs as a text table meant to be printed to a terminal.

The module provides :class:`TableRenderStr`. It knows nothing about the kind of
data it shows: the value of every pair describes its own row through the
:class:`CellRepresentable` protocol, and the caller supplies the column headers,
for example :data:`~src.part7.constants.TABLE_HEADERS_PRODUCT` or
:data:`~src.part7.constants.TABLE_HEADERS_STATS`.
"""

from collections.abc import Iterable, Sequence
from typing import Protocol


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
    """Renderer of key-value pairs as a string table with data-sized columns."""

    # Character that separates the cells of a table row and frames it on both
    # sides.
    # TODO: замените заглушку на корректное значение, см. TASK.md
    COLUMN_DELIMITER = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        headers_list = [str(h) for h in headers]
        rows_data: list[list[str]] = []
        for key, value in data:
            cells = value.get_cell_representation(str(key))
            if len(cells) != len(headers_list):
                raise ValueError(
                    f"Row has {len(cells)} cells, but expected {len(headers_list)}"
                )
            rows_data.append([str(cell) for cell in cells])

        all_rows = [headers_list] + rows_data
        widths = [
            max(len(row[i]) for row in all_rows) for i in range(len(headers_list))
        ]

        def format_row(row: Sequence[str]) -> str:
            return (
                f"{cls.COLUMN_DELIMITER} "
                + f" {cls.COLUMN_DELIMITER} ".join(
                    v.ljust(w) for v, w in zip(row, widths)
                )
                + f" {cls.COLUMN_DELIMITER}"
            )

        delimiter = cls.COLUMN_DELIMITER
        separator = (
            f"{delimiter}-"
            + f"-{delimiter}-".join("-" * w for w in widths)
            + f"-{delimiter}"
        )
        lines = [format_row(headers_list), separator]
        lines.extend(format_row(row) for row in rows_data)

        return "\n".join(lines)

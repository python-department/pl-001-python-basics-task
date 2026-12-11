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
    """Renderer of key-value pairs as a string table with data-sized columns."""


    COLUMN_DELIMITER: Final[str] = "|"

    @staticmethod
    def _get_col_widths(
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
    ) -> list[int]:
        widths = [len(header) for header in headers]
        for row in rows:
            for index, cell in enumerate(row):
                widths[index] = max(widths[index], len(cell))
        return widths

    @classmethod
    def _form_row(cls, row: Sequence[str], widths: Sequence[int]) -> str:
        cells: list[str] = []
        for index, cell in enumerate(row):
            width = widths[index]
            cells.append(f" {cell:<{width}} ")

        delimiter = cls.COLUMN_DELIMITER
        return f"{delimiter}{delimiter.join(cells)}{delimiter}"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        rows: list[Sequence[str]] = []
        for key, value in data:
            row = value.get_cell_representation(str(key))
            if len(row) != len(headers):
                raise ValueError
        
            rows.append(row)
        
        widths = cls._get_col_widths(headers, rows)
        delimiter = cls.COLUMN_DELIMITER
        dash = ["-" * (width + 2) for width in widths]
        separator = f"{delimiter}{delimiter.join(dash)}{delimiter}"
        
        lines = [cls._form_row(headers, widths), separator]
        for row in rows:
            lines.append(cls._form_row(row, widths))
        
        return "\n".join(lines)

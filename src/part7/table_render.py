"""Rendering of data pairs as a text table meant to be printed to a terminal.

The module provides :class:`TableRenderStr`. It knows nothing about the kind of
data it shows: every value describes its own row through the
:class:`CellRepresentable` protocol, and the caller supplies the column headers,
for example :data:`~src.part7.constants.TABLE_HEADERS_PRODUCT` or
:data:`~src.part7.constants.TABLE_HEADERS_STATS`.
"""

from collections.abc import Iterable, Sequence
from typing import Final, Protocol


CELL_PADDING: Final[int] = 2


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
    COLUMN_DELIMITER: Final[str] = "|"

    @staticmethod
    def _get_column_widths(rows: list[list[str]], headers: Sequence[str]) -> list[int]:
        if not rows:
            return [len(header) for header in headers]

        # zip(*rows) транспонирует матрицу, превращая столбцы в строки.
        # Это избавляет от использования range(len(...))
        return [
            max(len(header), *(len(cell) for cell in col))
            for header, col in zip(headers, zip(*rows))
        ]

    @classmethod
    def _format_table_row(cls, cells: Sequence[str], widths: Sequence[int]) -> str:
        pad_cells = [cell.ljust(width) for cell, width in zip(cells, widths)]
        inner = f" {cls.COLUMN_DELIMITER} ".join(pad_cells)
        return f"{cls.COLUMN_DELIMITER} {inner} {cls.COLUMN_DELIMITER}"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        data_rows = [
            list(value.get_cell_representation(str(key))) for key, value in data
        ]
        if any(len(row) != len(headers) for row in data_rows):
            raise ValueError
        widths = cls._get_column_widths(data_rows, headers)

        header_line = cls._format_table_row(list(headers), widths)

        inner_sep = cls.COLUMN_DELIMITER.join("-" * (w + CELL_PADDING) for w in widths)
        sep_line = f"{cls.COLUMN_DELIMITER}{inner_sep}{cls.COLUMN_DELIMITER}"

        data_lines = [cls._format_table_row(row, widths) for row in data_rows]
        return "\n".join([header_line, sep_line, *data_lines])

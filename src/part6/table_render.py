"""Rendering of a mapping as a text table meant to be printed to a terminal.

The module provides :class:`TableRenderStr`. It knows nothing about the kind of
data it shows: every value of the mapping describes its own row through the
:class:`CellRepresentable` protocol, and the caller supplies the column headers,
for example :data:`~src.part6.constants.TABLE_HEADERS_PRODUCT` or
:data:`~src.part6.constants.TABLE_HEADERS_STATS`.
"""

from collections.abc import Mapping, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    """An object that can describe itself as one row of a table.

    :class:`~src.part6.models.product.Product` and
    :class:`~src.part6.models.stats.CallStat` satisfy this protocol.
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
    """Renderer of a mapping as a string table with data-sized columns."""

    # Character that separates the cells of a table row and frames it on both
    # sides.
    COLUMN_DELIMITER: Final[str] = "|"
    SEPARATOR_CHAR: Final[str] = "-"
    CELL_PADDING: Final[int] = 2

    @classmethod
    def _format_row(cls, row: Sequence[str], col_length: list[int]) -> str:
        line = cls.COLUMN_DELIMITER
        for cell, width in zip(row, col_length, strict=True):
            line = f"{line} {cell.ljust(width)} {cls.COLUMN_DELIMITER}"
        return line

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Mapping[K, V], headers: Sequence[str]
    ) -> str:
        """Render a mapping as a text table with data-sized columns.

        Every key-value pair of ``data`` becomes one row: the value is asked for
        its cells and receives the key, converted with ``str``, as the row
        label. Each column is made exactly as wide as the longest value it
        carries in this call (its header counted), so the columns line up when
        the string is printed to a terminal and no value is ever truncated.

        Args:
            data: The mapping to render.
            headers: The header label of each column, left to right.

        Returns:
            A multi-line string: a header row, a dashed separator row, then one
            row per pair of ``data``, in the order ``data`` iterates in. When
            ``data`` is empty only the header and separator rows are returned,
            sized to the header labels.

        Raises:
            ValueError: If the number of cells of a row differs from the number
                of headers.
        """
        rows: list[Sequence[str]] = []
        for key, item in data.items():
            row = item.get_cell_representation(str(key))
            if len(row) != len(headers):
                raise ValueError(f"Expected {len(headers)} cells, got {len(row)}")
            rows.append(row)

        col_length = [len(header) for header in headers]
        for row in rows:
            for index, element in enumerate(row):
                col_length[index] = max(col_length[index], len(element))

        string_headers = cls._format_row(headers, col_length)

        separator = cls.COLUMN_DELIMITER
        for width in col_length:
            dashes = cls.SEPARATOR_CHAR * (width + cls.CELL_PADDING)
            separator = f"{separator}{dashes}{cls.COLUMN_DELIMITER}"

        table = [string_headers, separator]
        for row in rows:
            table.append(cls._format_row(row, col_length))

        return "\n".join(table)

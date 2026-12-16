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

    # Character that separates the cells of a table row and frames it on both
    # sides.
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        """Render key-value pairs as a text table with data-sized columns.

        Every key-value pair of ``data`` becomes one row: the value is asked for
        its cells and receives the key, converted with ``str``, as the row
        label. Each column is made exactly as wide as the longest value it
        carries in this call (its header counted), so the columns line up when
        the string is printed to a terminal and no value is ever truncated.

        Args:
            data: The ``(key, value)`` pairs to render. They are read once.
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
        header_cells = list(headers)
        header_count = len(header_cells)

        rows: list[list[str]] = cls._get_rows(data, header_count)

        widths = cls._count_columns_widths(rows, header_cells)

        delimiter = cls.COLUMN_DELIMITER
        lines = cls._get_lines(rows, widths, header_cells, delimiter)

        return "\n".join(lines)

    @staticmethod
    def _format_row(cells: Sequence[str], widths: Sequence[int], delimiter: str) -> str:
        """Pad every cell to its column width and frame the row."""
        padded = [cell.ljust(width) for cell, width in zip(cells, widths, strict=True)]
        inner_delimiter = f" {delimiter} "
        return f"{delimiter} {inner_delimiter.join(padded)} {delimiter}"

    @staticmethod
    def _format_separator(widths: Sequence[int], delimiter: str) -> str:
        """Build the dashed line under the header row."""
        segments = ["-" * (width + 2) for width in widths]
        return f"{delimiter}{delimiter.join(segments)}{delimiter}"

    @staticmethod
    def _get_rows[K, V: CellRepresentable](
        data: Iterable[tuple[K, V]], header_count: int
    ) -> list[list[str]]:
        rows: list[list[str]] = []
        for cell_id, item in data:
            cells = list(item.get_cell_representation(str(cell_id)))
            if len(cells) != header_count:
                raise ValueError(
                    f"row {cell_id!r} has {len(cells)} cells, expected {header_count}"
                )
            rows.append(cells)
        return rows

    @staticmethod
    def _count_columns_widths(
        rows: list[list[str]], headers: Sequence[str]
    ) -> list[int]:
        widths: list[int] = [len(h) for h in headers]
        for row in rows:
            for index, cell in enumerate(row):
                widths[index] = max(widths[index], len(cell))
        return widths

    @staticmethod
    def _get_lines(
        rows: list[list[str]],
        widths: Sequence[int],
        headers: Sequence[str],
        delimiter: str,
    ) -> list[str]:
        lines = [
            TableRenderStr._format_row(headers, widths, delimiter),
            TableRenderStr._format_separator(widths, delimiter),
        ]
        for row in rows:
            lines.append(TableRenderStr._format_row(row, widths, delimiter))
        return lines

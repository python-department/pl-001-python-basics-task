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


def _format_row(cells: Sequence[str], widths: Sequence[int], delimiter: str) -> str:
    parts = []
    for i in range(len(cells)):
        spaces = widths[i] - len(cells[i])
        parts.append(cells[i] + " " * spaces)

    middle = " " + delimiter + " "
    return delimiter + " " + middle.join(parts) + " " + delimiter


def _format_separator(widths: Sequence[int], delimiter: str) -> str:
    parts = []
    for width in widths:
        parts.append("-" * (width + 2))
    return delimiter + delimiter.join(parts) + delimiter


class TableRenderStr:
    """Renderer of a mapping as a string table with data-sized columns."""

    # Character that separates the cells of a table row and frames it on both
    # sides.
    COLUMN_DELIMITER: Final[str] = "|"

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
        header_cell = []
        for header in headers:
            header_cell.append(str(header))
        header_count = len(header_cell)

        rows = []

        for id_of_cell, item in data.items():
            cells = [
                str(cell) for cell in item.get_cell_representation(str(id_of_cell))
            ]

            if len(cells) != header_count:
                raise ValueError
            rows.append(cells)

        widths = []
        for header in header_cell:
            widths.append(len(header))

        for row in rows:
            for i in range(len(row)):
                widths[i] = max(widths[i], len(row[i]))

        delimiter = cls.COLUMN_DELIMITER
        line = []
        line.append(_format_row(header_cell, widths, delimiter))
        line.append(_format_separator(widths, delimiter))

        for row in rows:
            line.append(_format_row(row, widths, delimiter))

        return "\n".join(line)

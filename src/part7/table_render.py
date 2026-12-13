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
        rows = []

        for key, value in data:
            row = tuple(value.get_cell_representation(str(key)))

            if len(row) != len(headers):
                raise ValueError

            rows.append(row)

        columns = tuple(zip(headers, *rows))

        column_width = [max(map(len, column)) for column in columns]

        header = (
            f"{cls.COLUMN_DELIMITER} "
            + f" {cls.COLUMN_DELIMITER} ".join(
                f"{value:<{width}}" for value, width in zip(headers, column_width)
            )
            + f" {cls.COLUMN_DELIMITER}"
        )
        
        separator = (
            cls.COLUMN_DELIMITER
            + cls.COLUMN_DELIMITER.join("-" * (width + 2) for width in column_width)
            + cls.COLUMN_DELIMITER
        )
        
        formatted_rows = [
            (
                f"{cls.COLUMN_DELIMITER} "
                + f" {cls.COLUMN_DELIMITER} ".join(
                    f"{value:<{width}}" for value, width in zip(row, column_width)
                )
                + f" {cls.COLUMN_DELIMITER}"
            )
             for row in rows
        ]
        
        return "\n".join([header, separator, *formatted_rows])
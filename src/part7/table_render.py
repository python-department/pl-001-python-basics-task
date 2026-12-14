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
    _SEPARATOR_CHAR: Final[str] = "-"
    _CELL_PADDING: Final[str] = " "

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
        table = [list(headers)]

        for row_id, value in data:
            cells = list(value.get_cell_representation(str(row_id)))

            if len(cells) != len(headers):
                raise ValueError(
                    f"row {row_id} has {len(cells)} cells, expected {len(headers)}"
                )

            table.append(cells)

        widths = [
            max(len(row[index]) for row in table) for index in range(len(headers))
        ]
        lines = [cls._get_row_str(table[0], widths), cls._get_separator_str(widths)]

        for cells in table[1:]:
            lines.append(cls._get_row_str(cells, widths))

        return "\n".join(lines)

    @classmethod
    def _get_row_str(cls, cells: list[str], widths: list[int]) -> str:
        cells_with_spaces = []

        for index, cell in enumerate(cells):
            cells_with_spaces.append(
                f"{cls._CELL_PADDING}{cell.ljust(widths[index])}{cls._CELL_PADDING}"
            )

        middle = cls.COLUMN_DELIMITER.join(cells_with_spaces)

        return f"{cls.COLUMN_DELIMITER}{middle}{cls.COLUMN_DELIMITER}"

    @classmethod
    def _get_separator_str(cls, widths: list[int]) -> str:
        dashes = []

        for width in widths:
            dashes.append(cls._SEPARATOR_CHAR * (width + 2 * len(cls._CELL_PADDING)))

        middle = cls.COLUMN_DELIMITER.join(dashes)

        return f"{cls.COLUMN_DELIMITER}{middle}{cls.COLUMN_DELIMITER}"

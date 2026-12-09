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
    SEPARATOR_FILL: Final[str] = "-"
    CELL_PADDING: Final[int] = 1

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
        rows = [
            cls._get_row(str(key), item, len(headers)) for key, item in data.items()
        ]
        widths = [
            max(len(cell) for cell in column)
            for column in zip(headers, *rows, strict=True)
        ]
        lines = [
            cls._format_row(headers, widths),
            cls._format_separator(widths),
            *(cls._format_row(row, widths) for row in rows),
        ]
        return "\n".join(lines)

    @classmethod
    def _get_row(
        cls,
        cell_id: str,
        item: CellRepresentable,
        columns_amount: int,
    ) -> list[str]:
        cells = [str(cell) for cell in item.get_cell_representation(cell_id)]
        if len(cells) != columns_amount:
            raise ValueError(f"expected {columns_amount} cells, got {len(cells)}")
        return cells

    @classmethod
    def _format_row(cls, cells: Sequence[str], widths: Sequence[int]) -> str:
        padded = (cell.ljust(width) for cell, width in zip(cells, widths, strict=True))
        gap = " " * cls.CELL_PADDING
        inner = f"{gap}{cls.COLUMN_DELIMITER}{gap}".join(padded)
        return f"{cls.COLUMN_DELIMITER}{gap}{inner}{gap}{cls.COLUMN_DELIMITER}"

    @classmethod
    def _format_separator(cls, widths: Sequence[int]) -> str:
        dashes = cls.COLUMN_DELIMITER.join(
            cls.SEPARATOR_FILL * (width + 2 * cls.CELL_PADDING) for width in widths
        )
        return f"{cls.COLUMN_DELIMITER}{dashes}{cls.COLUMN_DELIMITER}"

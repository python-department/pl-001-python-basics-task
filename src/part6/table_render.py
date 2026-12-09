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

        data_rows: list[Sequence[str]] = []

        for key, value in data.items():
            cells = value.get_cell_representation(str(key))
            if len(cells) != len(headers):
                raise ValueError(
                    "The number of cells does not match the number of headers"
                )
            data_rows.append(cells)

        col_widths = [
            max((len(header), *(len(row[col]) for row in data_rows)))
            for col, header in enumerate(headers)
        ]

        def wrap_cells(cells: Sequence[str]) -> str:
            return (
                cls.COLUMN_DELIMITER
                + cls.COLUMN_DELIMITER.join(cells)
                + cls.COLUMN_DELIMITER
            )

        def format_row(row: Sequence[str]) -> str:
            padded = [f" {val.ljust(width)} " for val, width in zip(row, col_widths)]
            return wrap_cells(padded)

        separator = wrap_cells(["-" * (w + 2) for w in col_widths])

        return "\n".join(
            [
                format_row(headers),
                separator,
                *(format_row(row) for row in data_rows),
            ]
        )

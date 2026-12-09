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


def make_table(
    headers: Sequence[str], rows: list[Sequence[str]], delimiter: str = "|"
) -> str:
    width = [len(i) for i in headers]
    for row in rows:
        for i, text in enumerate(row):
            width[i] = max(width[i], len(text))

    lines = []
    header_text = [f" {header:<{width[i]}} " for i, header in enumerate(headers)]
    lines.append(delimiter + delimiter.join(header_text) + delimiter)

    stop_line = ["-" * (w + 2) for w in width]
    lines.append(delimiter + delimiter.join(stop_line) + delimiter)

    for row in rows:
        texts = [f" {text:<{width[i]}} " for i, text in enumerate(row)]
        lines.append(delimiter + delimiter.join(texts) + delimiter)

    return "\n".join(lines)


class TableRenderStr:
    """Renderer of a mapping as a string table with data-sized columns."""

    # Character that separates the cells of a table row and frames it on both
    # sides.
    # TODO: замените заглушку на корректное значение, см. TASK.md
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
        # TODO: реализуйте функцию
        rows: list[Sequence[str]] = []
        for key, item in data.items():
            row = item.get_cell_representation(str(key))
            if len(row) != len(headers):
                raise ValueError(
                    f"wrong number of cells in row, {len(row)} cells have to be {len(headers)}"
                )
            rows.append(row)

        return make_table(headers, rows, cls.COLUMN_DELIMITER)

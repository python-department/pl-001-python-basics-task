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
        data_strings = [elem.get_cell_representation(str(key)) for key, elem in data]

        if data_strings:
            table_len_columns = tuple(
                cls._find_max(data_strings, headers, i) for i in range(4)
            )
        else:
            table_len_columns = tuple(len(i) for i in headers)

        first_string = cls._make_string(headers, table_len_columns)

        second_string = (
            "|" + "|".join("-" * (length + 2) for length in table_len_columns) + "|"
        )

        other_strings = "\n".join(
            [cls._make_string(string, table_len_columns) for string in data_strings]
        )

        return first_string + "\n" + second_string + "\n" + other_strings

    @staticmethod
    def _make_string(
        string: Sequence[str],
        table_len_columns: Sequence[int],
    ) -> str:
        if len(string) != len(table_len_columns):
            raise ValueError
        return (
            "|"
            + "|".join(
                str(el).ljust(length + 1).rjust(length + 2)
                for el, length in zip(string, table_len_columns)
            )
            + "|"
        )

    @staticmethod
    def _find_max(data: list[Sequence[str]], headers: Sequence[str], index: int) -> int:
        return max(
            len(max(data, key=lambda string: len(string[index]))[index]),
            len(headers[index]),
        )

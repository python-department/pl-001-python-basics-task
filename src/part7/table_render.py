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
    def get_cell_representation(
        self,
        cell_id: str,
    ) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls,
        data: Iterable[tuple[K, V]],
        headers: Sequence[str],
    ) -> str:
        rows = []

        for key, value in data:
            row = value.get_cell_representation(str(key))

            if len(row) != len(headers):
                raise ValueError("Number of cells does not match number of headers")

            rows.append(row)

        widths = []

        for index, header in enumerate(headers):
            width = len(header)

            for row in rows:
                width = max(width, len(row[index]))

            widths.append(width)

        def format_row(row: Sequence[str]) -> str:
            cells = []

            for index, cell in enumerate(row):
                cells.append(cell.ljust(widths[index]))

            return (
                cls.COLUMN_DELIMITER
                + " "
                + f" {cls.COLUMN_DELIMITER} ".join(cells)
                + " "
                + cls.COLUMN_DELIMITER
            )

        header = format_row(headers)

        separator = (
            cls.COLUMN_DELIMITER
            + cls.COLUMN_DELIMITER.join("-" * (width + 2) for width in widths)
            + cls.COLUMN_DELIMITER
        )

        result = [header, separator]

        for row in rows:
            result.append(format_row(row))

        return "\n".join(result)

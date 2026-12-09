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
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Mapping[K, V], headers: Sequence[str]
    ) -> str:
        rows: list[Sequence[str]] = []
        for key, item in data.items():
            row = item.get_cell_representation(str(key))
            if len(row) != len(headers):
                raise ValueError(
                    f"Row length ({len(row)}) does not match headers length ({len(headers)})"
                )
            rows.append(row)

        widths: list[int] = []
        for column, header in enumerate(headers):
            width = len(header)
            for row in rows:
                width = max(width, len(row[column]))
            widths.append(width)

        def format_row(cells: Sequence[str]) -> str:
            formatted_cells = [
                f" {cell.ljust(width)} " for cell, width in zip(cells, widths)
            ]
            return (
                cls.COLUMN_DELIMITER
                + cls.COLUMN_DELIMITER.join(formatted_cells)
                + cls.COLUMN_DELIMITER
            )

        header_line = format_row(headers)
        separator_line = (
            cls.COLUMN_DELIMITER
            + cls.COLUMN_DELIMITER.join("-" * (width + 2) for width in widths)
            + cls.COLUMN_DELIMITER
        )

        lines = [header_line, separator_line]
        lines.extend(format_row(row) for row in rows)
        return "\n".join(lines)

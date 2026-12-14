"""Rendering of key-value pairs as a text table meant to be printed to a terminal.

The module provides :class:`TableRenderStr`. It knows nothing about the kind of
data it shows: the value of every pair describes its own row through the
:class:`CellRepresentable` protocol, and the caller supplies the column headers,
for example :data:`~src.part7.constants.TABLE_HEADERS_PRODUCT` or
:data:`~src.part7.constants.TABLE_HEADERS_STATS`.
"""

from collections.abc import Iterable, Sequence
from typing import Final, Protocol

from .constants import CELL_PADDING


class CellRepresentable(Protocol):
    """An object that can describe itself as one row of a table.

    :class:`~src.part7.models.product.Product` and
    :class:`~src.part7.models.stats.CallStat` satisfy this protocol.
    """

    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    """Renderer of key-value pairs as a string table with data-sized columns."""

    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        rows = cls._build_rows(data, headers)
        widths = cls._column_widths(headers, rows)

        lines = [
            cls._format_row(headers, widths),
            cls._build_separator(widths),
            *(cls._format_row(row, widths) for row in rows),
        ]
        return "\n".join(lines)

    @classmethod
    def _build_rows[K, V: CellRepresentable](
        cls,
        data: Iterable[tuple[K, V]],
        headers: Sequence[str],
    ) -> list[Sequence[str]]:
        rows: list[Sequence[str]] = []
        for key, item in data:
            row = item.get_cell_representation(str(key))
            if len(row) != len(headers):
                raise ValueError
            rows.append(row)
        return rows

    @staticmethod
    def _column_widths(
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
    ) -> list[int]:
        widths: list[int] = []
        for column, header in enumerate(headers):
            width = len(header)
            for row in rows:
                width = max(width, len(row[column]))
            widths.append(width)
        return widths

    @classmethod
    def _format_row(
        cls,
        cells: Sequence[str],
        widths: Sequence[int],
    ) -> str:
        formatted_cells = [
            f" {cell.ljust(width)} " for cell, width in zip(cells, widths)
        ]
        return f"{cls.COLUMN_DELIMITER}{cls.COLUMN_DELIMITER.join(formatted_cells)}{cls.COLUMN_DELIMITER}"

    @classmethod
    def _build_separator(cls, widths: Sequence[int]) -> str:
        segments = ["-" * (width + CELL_PADDING) for width in widths]
        return f"{cls.COLUMN_DELIMITER}{cls.COLUMN_DELIMITER.join(segments)}{cls.COLUMN_DELIMITER}"

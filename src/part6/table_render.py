"""Rendering of a mapping as a text table meant to be printed to a terminal.

The module provides :class:`TableRenderStr`. It knows nothing about the kind of
data it shows: every value of the mapping describes its own row through the
:class:`CellRepresentable` protocol, and the caller supplies the column headers,
for example :data:`~src.part6.constants.TABLE_HEADERS_PRODUCT` or
:data:`~src.part6.constants.TABLE_HEADERS_STATS`.
"""

from collections.abc import Mapping, Sequence
from typing import Final, Protocol, TypeVar

K = TypeVar("K")


class CellRepresentable(Protocol):

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table(
        cls,
        data: Mapping[K, CellRepresentable],
        headers: Sequence[str],
    ) -> str:
        rows: list[list[str]] = [list(headers)]
        for key, value in data.items():
            cells = list(value.get_cell_representation(str(key)))
            if len(cells) != len(headers):
                raise ValueError(
                    "The number of cells must match the number of headers"
                )
            rows.append(cells)

        widths = [
            max(len(row[column]) for row in rows)
            for column in range(len(headers))
        ]

        def render_row(row: Sequence[str]) -> str:
            padded_cells = [
                f" {cell.ljust(widths[index])} "
                for index, cell in enumerate(row)
            ]
            return (
                cls.COLUMN_DELIMITER
                + cls.COLUMN_DELIMITER.join(padded_cells)
                + cls.COLUMN_DELIMITER
            )

        header = render_row(rows[0])
        separator = (
            cls.COLUMN_DELIMITER
            + cls.COLUMN_DELIMITER.join("-" * (width + 2) for width in widths)
            + cls.COLUMN_DELIMITER
        )
        return "\n".join([header, separator] + [render_row(row) for row in rows[1:]])
from collections.abc import Iterable, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"
    CELL_PADDING: Final[int] = 2

    @classmethod
    def _format_row(cls, row: Sequence[str], widths: Sequence[int]) -> str:
        delimiter = cls.COLUMN_DELIMITER

        cells = f" {delimiter} ".join(
            cell.ljust(width) for cell, width in zip(row, widths, strict=True)
        )

        return f"{delimiter} {cells} {delimiter}"

    @classmethod
    def _format_separator(cls, widths: Sequence[int]) -> str:
        delimiter = cls.COLUMN_DELIMITER

        cells = delimiter.join("-" * (width + cls.CELL_PADDING) for width in widths)

        return f"{delimiter}{cells}{delimiter}"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        rows = [headers]

        for key, value in data:
            row = value.get_cell_representation(str(key))

            if len(row) != len(headers):
                raise ValueError("Number of cells does not match number of headers")

            rows.append(row)

        widths = [max(map(len, column)) for column in zip(*rows, strict=True)]

        return "\n".join(
            [
                cls._format_row(headers, widths),
                cls._format_separator(widths),
                *(cls._format_row(row, widths) for row in rows[1:]),
            ]
        )

"""Rendering of key-value pairs as a text table meant to be printed to a terminal."""

from collections.abc import Iterable, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    """An object that can describe itself as one row of a table."""

    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    """Renderer of key-value pairs as a string table with data-sized columns."""

    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        num_columns = len(headers)
        rows: list[Sequence[str]] = []
        column_widths = [len(header) for header in headers]

        for key, item in data:
            row = item.get_cell_representation(str(key))
            if len(row) != num_columns:
                raise ValueError(
                    f"Expected {num_columns} cells, got {len(row)} for row {key!r}"
                )
            rows.append(row)
            for idx, cell in enumerate(row):
                column_widths[idx] = max(column_widths[idx], len(cell))

        delim = cls.COLUMN_DELIMITER

        header_cells = [
            headers[idx].ljust(column_widths[idx]) for idx in range(num_columns)
        ]
        header_line = f"{delim} {f' {delim} '.join(header_cells)} {delim}"

        sep_cells = ["-" * (width + 2) for width in column_widths]
        sep_line = f"{delim}{delim.join(sep_cells)}{delim}"

        lines = [header_line, sep_line]

        for row in rows:
            row_cells = [
                row[idx].ljust(column_widths[idx]) for idx in range(num_columns)
            ]
            lines.append(f"{delim} {f' {delim} '.join(row_cells)} {delim}")

        return "\n".join(lines)

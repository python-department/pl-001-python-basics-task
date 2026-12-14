from collections.abc import Iterable, Sequence
from typing import ClassVar, Protocol


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: ClassVar[str] = "|"

    @classmethod
    def _compute_widths(
        cls, rows: list[list[str]], headers: Sequence[str]
    ) -> list[int]:
        widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(cell))
        return widths

    @classmethod
    def _format_row(
        cls, cells: Sequence[str], widths: list[int], delimiter: str
    ) -> str:
        padded = [cell.ljust(widths[i]) for i, cell in enumerate(cells)]
        return f"{delimiter} {' | '.join(padded)} {delimiter}"

    @classmethod
    def _format_separator(cls, widths: list[int], delimiter: str) -> str:
        return delimiter + delimiter.join("-" * (w + 2) for w in widths) + delimiter

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        rows: list[list[str]] = []
        for key, value in data:
            cells = list(value.get_cell_representation(str(key)))
            if len(cells) != len(headers):
                raise ValueError(
                    f"row {key!r} has {len(cells)} cells, expected {len(headers)}"
                )
            rows.append(cells)

        widths = cls._compute_widths(rows, headers)
        delimiter = cls.COLUMN_DELIMITER
        lines = [
            cls._format_row(headers, widths, delimiter),
            cls._format_separator(widths, delimiter),
        ]
        lines.extend(cls._format_row(r, widths, delimiter) for r in rows)
        return "\n".join(lines)

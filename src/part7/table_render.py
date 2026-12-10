from collections.abc import Iterable, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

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

        widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(cell))

        d = cls.COLUMN_DELIMITER

        def line(cells: list[str]) -> str:
            return (
                d
                + " "
                + f" {d} ".join(cell.ljust(widths[i]) for i, cell in enumerate(cells))
                + " "
                + d
            )

        header_line = line(list(headers))
        sep = d + d.join("-" * (w + 2) for w in widths) + d
        body = [line(r) for r in rows]
        return "\n".join([header_line, sep, *body])

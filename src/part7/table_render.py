from collections.abc import Iterable, Sequence
from typing import Final, Protocol, TypeVar


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


K = TypeVar("K")
V = TypeVar("V", bound=CellRepresentable)


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table(
        cls,
        data: Iterable[tuple[K, V]],
        headers: Sequence[str],
    ) -> str:
        header_cells = tuple(headers)
        rows: list[tuple[str, ...]] = []
        for key, item in data:
            cells = tuple(item.get_cell_representation(str(key)))
            if len(cells) != len(header_cells):
                raise ValueError(
                    f"row has {len(cells)} cells, expected {len(header_cells)}"
                )
            rows.append(cells)

        widths = tuple(
            max(
                (len(header_cells[i]), *(len(row[i]) for row in rows)),
            )
            for i in range(len(header_cells))
        )

        def draw(cells: Sequence[str]) -> str:
            padded = [cell.ljust(width) for cell, width in zip(cells, widths)]
            return (
                cls.COLUMN_DELIMITER
                + " "
                + f" {cls.COLUMN_DELIMITER} ".join(padded)
                + " "
                + cls.COLUMN_DELIMITER
            )

        header_line = draw(header_cells)
        sep_line = (
            cls.COLUMN_DELIMITER
            + cls.COLUMN_DELIMITER.join("-" * (w + 2) for w in widths)
            + cls.COLUMN_DELIMITER
        )
        body = [draw(row) for row in rows]
        return "\n".join([header_line, sep_line, *body])

from collections.abc import Mapping, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        """Return the cell strings of the object's row, left to right.

        Args:
            cell_id: The label of the row.

        Returns:
            One string per table column.
        """
        ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Mapping[K, V], headers: Sequence[str]
    ) -> str:
        rows: list[list[str]] = []
        for key, value in data.items():
            cells = list(value.get_cell_representation(str(key)))
            if len(cells) != len(headers):
                raise ValueError(
                    f"row has {len(cells)} cells but {len(headers)} headers"
                )
            rows.append(cells)

        widths = [len(h) for h in headers]
        for cells in rows:
            for i, cell in enumerate(cells):
                widths[i] = max(widths[i], len(cell))

        def format_row(cells: Sequence[str]) -> str:
            return (
                cls.COLUMN_DELIMITER
                + cls.COLUMN_DELIMITER.join(
                    f" {c.ljust(w)} " for c, w in zip(cells, widths)
                )
                + cls.COLUMN_DELIMITER
            )

        def format_separator() -> str:x
            return (
                cls.COLUMN_DELIMITER
                + cls.COLUMN_DELIMITER.join("-" * (w + 2) for w in widths)
                + cls.COLUMN_DELIMITER
            )

        lines = [format_row(list(headers)), format_separator()]
        for cells in rows:
            lines.append(format_row(cells))
        return "\n".join(lines)

from typing import Iterable, Protocol, Sequence, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        ...


class TableRenderStr:
    COLUMN_DELIMITER = "|"

    @classmethod
    def render_table(
        cls,
        data: Iterable[tuple[K, V]],
        headers: Sequence[str],
    ) -> str:
        rows: list[tuple[str, ...]] = []

        for key, item in data:
            cells = item.get_cell_representation(str(key))
            if len(cells) != len(headers):
                raise ValueError(
                    "row cell count does not match header count"
                )
            rows.append(tuple(str(cell) for cell in cells))

        widths: list[int] = [len(header) for header in headers]

        for row in rows:
            for i, cell in enumerate(row):
                if len(cell) > widths[i]:
                    widths[i] = len(cell)

        def format_row(cells: Sequence[str]) -> str:
            parts = [
                f" {cell.ljust(widths[i])} "
                for i, cell in enumerate(cells)
            ]
            return (
                cls.COLUMN_DELIMITER
                + cls.COLUMN_DELIMITER.join(parts)
                + cls.COLUMN_DELIMITER
            )

        lines = [format_row(headers)]
        lines.append(
            cls.COLUMN_DELIMITER
            + cls.COLUMN_DELIMITER.join(
                "-" * (width + 2) for width in widths
            )
            + cls.COLUMN_DELIMITER
        )

        for row in rows:
            lines.append(format_row(row))

        return "\n".join(lines)
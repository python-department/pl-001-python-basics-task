from collections.abc import Iterable, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def _format_row(
        cls,
        cells: Sequence[str],
        column_widths: Sequence[int],
    ) -> str:
        return (
            f"{cls.COLUMN_DELIMITER} "
            + f" {cls.COLUMN_DELIMITER} ".join(
                cell.ljust(width) for cell, width in zip(cells, column_widths)
            )
            + f" {cls.COLUMN_DELIMITER}"
        )

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls,
        data: Iterable[tuple[K, V]],
        headers: Sequence[str],
    ) -> str:
        rows: list[Sequence[str]] = []

        for key, value in data:
            cells = value.get_cell_representation(str(key))

            if len(cells) != len(headers):
                raise ValueError()

            rows.append(cells)

        column_widths = [
            max([len(headers[index])] + [len(row[index]) for row in rows])
            for index in range(len(headers))
        ]

        header_row = cls._format_row(headers, column_widths)

        separator_row = (
            f"{cls.COLUMN_DELIMITER}-"
            + "-|-".join("-" * width for width in column_widths)
            + f"-{cls.COLUMN_DELIMITER}"
        )

        data_rows = [cls._format_row(row, column_widths) for row in rows]

        return "\n".join([header_row, separator_row, *data_rows])

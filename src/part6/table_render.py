from collections.abc import Mapping, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Mapping[K, V], headers: Sequence[str]
    ) -> str:
        rows: list[Sequence[str]] = []

        for key, value in data.items():
            cells = value.get_cell_representation(str(key))

            if len(cells) != len(headers):
                raise ValueError(
                    "The number of cells must match the number of headers."
                )

            rows.append(cells)

        column_widths = [
            max([len(headers[index])] + [len(row[index]) for row in rows])
            for index in range(len(headers))
        ]

        def format_row(cells: Sequence[str]) -> str:
            return (
                f"{cls.COLUMN_DELIMITER} "
                + f" {cls.COLUMN_DELIMITER} ".join(
                    cell.ljust(width) for cell, width in zip(cells, column_widths)
                )
                + f" {cls.COLUMN_DELIMITER}"
            )

        header_row = format_row(headers)

        separator_row = (
            f"{cls.COLUMN_DELIMITER}-"
            + "-|-".join("-" * width for width in column_widths)
            + f"-{cls.COLUMN_DELIMITER}"
        )

        data_rows = [format_row(row) for row in rows]

        return "\n".join([header_row, separator_row, *data_rows])

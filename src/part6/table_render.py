from collections.abc import Mapping, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls,
        data: Mapping[K, V],
        headers: Sequence[str],
    ) -> str:

        rows = [headers]

        for key, value in data.items():
            row = value.get_cell_representation(str(key))

            if len(row) != len(headers):
                raise ValueError("Number of cells does not match number of headers")

            rows.append(row)

        widths = [max(len(row[i]) for row in rows) for i in range(len(headers))]

        delimiter = cls.COLUMN_DELIMITER

        def format_row(row: Sequence[str]) -> str:
            return (
                delimiter
                + " "
                + f" {delimiter} ".join(
                    row[i].ljust(widths[i]) for i in range(len(headers))
                )
                + " "
                + delimiter
            )

        separator = (
            delimiter
            + delimiter.join("-" * (width + 2) for width in widths)
            + delimiter
        )

        return "\n".join(
            [
                format_row(headers),
                separator,
                *(format_row(row) for row in rows[1:]),
            ]
        )

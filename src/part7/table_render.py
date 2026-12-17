from collections.abc import Iterable, Sequence
from typing import Final, Protocol, TypeVar


class CellRepresentable(Protocol):
    def get_cell_representation(self, cell_id: str) -> Sequence[str]: ...


K = TypeVar("K")
V = TypeVar("V")


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        rows = []

        for cell_id, obj in data:
            row = obj.get_cell_representation(str(cell_id))
            rows.append(row)

        for row in rows:
            if len(row) != len(headers):
                raise ValueError(f"row has {len(row)} cells, expected {len(headers)}")

        first_str = cls.COLUMN_DELIMITER
        second_str = cls.COLUMN_DELIMITER
        width = []

        for i in range(len(headers)):
            width.append(max([len(headers[i])] + [len(row[i]) for row in rows]))

        for q in range(len(width)):
            first_part = (
                " "
                + headers[q]
                + (" " * (width[q] - len(headers[q]) + 1))
                + cls.COLUMN_DELIMITER
            )
            second_part = ("-" * (width[q] + 2)) + cls.COLUMN_DELIMITER

            first_str += first_part
            second_str += second_part

        data_lines = []
        for row in rows:
            data_str = cls.COLUMN_DELIMITER
            for j in range(len(row)):
                data_part = (
                    " "
                    + row[j]
                    + (" " * (width[j] - len(row[j]) + 1))
                    + cls.COLUMN_DELIMITER
                )
                data_str += data_part

            data_lines.append(data_str)

        return "\n".join([first_str, second_str] + data_lines)

from collections.abc import Mapping, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):
    """An object that can describe itself as one row of a table.

    :class:`~src.part6.models.product.Product` and
    :class:`~src.part6.models.stats.CallStat` satisfy this protocol.
    """

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        """Return the cell strings of the object's row, left to right.

        Args:
            cell_id: The label of the row.

        Returns:
            One string per table column.
        """
        ...


def size_check[K](
    values: Mapping[K, CellRepresentable], headers: Sequence[str]
) -> list[int]:  # находит нужные размеры столбцов

    column_size = []
    for header in headers:
        column_size.append(len(header))

    for key, value in values.items():
        items = value.get_cell_representation(str(key))
        if len(items) != len(headers):
            raise ValueError
        for i in range(len(items)):
            item = items[i]
            column_size[i] = max(len(item), column_size[i])

    return column_size


def output_line(
    values: Sequence[str],
    size: Sequence[int],
    delimiter: str,
) -> str:
    line = delimiter
    for item_id in range(len(values)):
        line += (
            f" {values[item_id]!s} "
            + " " * (size[item_id] - len(str(values[item_id])))
            + delimiter
        )
    return line + "\n"


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Mapping[K, V], headers: Sequence[str]
    ) -> str:

        rez = ""
        size = size_check(data, headers)

        rez += output_line(headers, size, cls.COLUMN_DELIMITER)

        for i in range(len(headers)):
            rez += cls.COLUMN_DELIMITER + "-" * (size[i] + 2)
        rez += cls.COLUMN_DELIMITER + "\n"

        for key, value in data.items():
            items = value.get_cell_representation(str(key))
            rez += output_line(items, size, cls.COLUMN_DELIMITER)

        if rez.endswith("\n"):
            return rez[:-1]
        return rez

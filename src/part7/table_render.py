from collections.abc import Iterable, Sequence
from typing import Final, Protocol


CELL_PADDING: Final[int] = 1


class CellRepresentable(Protocol):
    """An object that can describe itself as one row of a table.

    :class:`~src.part7.models.product.Product` and
    :class:`~src.part7.models.stats.CallStat` satisfy this protocol.
    """

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        """Return the cell strings of the object's row, left to right.

        Args:
            cell_id: The label of the row.

        Returns:
            One string per table column.
        """
        ...


def size_check[K, V: CellRepresentable](
    values: Iterable[tuple[K, V]], headers: Sequence[str]
) -> list[int]:  # находит нужные размеры столбцов

    column_size = []
    for header in headers:
        column_size.append(len(header))

    for key, value in values:
        items = value.get_cell_representation(str(key))
        if len(items) != len(headers):
            raise ValueError
        for i, item in enumerate(items):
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
            f"{' ' * CELL_PADDING}"
            f"{values[item_id]!s:<{size[item_id]}}"
            f"{' ' * CELL_PADDING}{delimiter}"
        )
    return line + "\n"


class TableRenderStr:
    COLUMN_DELIMITER = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Iterable[tuple[K, V]], headers: Sequence[str]
    ) -> str:
        rows = list(data)

        res = ""
        sizes = size_check(rows, headers)

        res += output_line(headers, sizes, cls.COLUMN_DELIMITER)

        for column_size in sizes:
            res += f"{cls.COLUMN_DELIMITER}{'-' * (column_size + 2 * CELL_PADDING)}"

        res += f"{cls.COLUMN_DELIMITER}\n"

        for key, value in rows:
            items = value.get_cell_representation(str(key))
            res += output_line(items, sizes, cls.COLUMN_DELIMITER)

        if res.endswith("\n"):
            return res[:-1]
        return res

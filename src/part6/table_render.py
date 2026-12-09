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


class TableRenderStr:  ## разбил на отдельные ф-ции чтобы не попасть под S2
    """Renderer of a mapping as a string table with data-sized columns."""

    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Mapping[K, V], headers: Sequence[str]
    ) -> str:

        rows = [obj.get_cell_representation(str(key)) for key, obj in data.items()]

        if not all(len(row) == len(headers) for row in rows):
            raise ValueError

        maxlens = cls._column_widths(headers, rows)
        header_str = cls._render_header(headers, maxlens)
        separating_str = cls._render_separator(maxlens)
        body_str = cls._render_body(rows, maxlens)

        return header_str + "\n" + separating_str + body_str

    @classmethod
    def _column_widths(
        cls, headers: Sequence[str], rows: Sequence[Sequence[str]]
    ) -> list[int]:
        lens = {title: [len(title)] for title in headers}
        for row in rows:
            for category, info in zip(headers, row):
                lens[category].append(len(info))
        return list(map(max, lens.values()))

    @classmethod
    def _render_header(cls, headers: Sequence[str], maxlens: Sequence[int]) -> str:
        header_str = cls.COLUMN_DELIMITER
        for header, length in zip(headers, maxlens):
            header_str += f" {header.ljust(length)} {cls.COLUMN_DELIMITER}"
        return header_str

    @classmethod
    def _render_separator(cls, maxlens: Sequence[int]) -> str:
        separating_str = cls.COLUMN_DELIMITER
        for length in maxlens:
            separating_str += f"-{'-' * length}-{cls.COLUMN_DELIMITER}"
        return separating_str

    @classmethod
    def _render_body(cls, rows: Sequence[Sequence[str]], maxlens: Sequence[int]) -> str:
        body_str = ""
        for row in rows:
            body_str += "\n" + cls.COLUMN_DELIMITER
            for info, length in zip(row, maxlens):
                body_str += f" {info.ljust(length)} {cls.COLUMN_DELIMITER}"
        return body_str

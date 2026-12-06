"""Rendering of a mapping as a text table meant to be printed to a terminal.

The module provides :class:`TableRenderStr`. It knows nothing about the kind of
data it shows: every value of the mapping describes its own row through the
:class:`CellRepresentable` protocol, and the caller supplies the column headers,
for example :data:`~src.part6.constants.TABLE_HEADERS_PRODUCT` or
:data:`~src.part6.constants.TABLE_HEADERS_STATS`.
"""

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


class TableRenderStr:
    """Renderer of a mapping as a string table with data-sized columns."""

    # Character that separates the cells of a table row and frames it on both
    # sides.
    COLUMN_DELIMITER: Final[str] = "|"

    from collections.abc import Mapping, Sequence
from typing import Final, Protocol


class CellRepresentable(Protocol):

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        ...


class TableRenderStr:
    COLUMN_DELIMITER: Final[str] = "|"

    @classmethod
    def get_columns_values(
        cls, headers: Sequence[str]
    ) -> list[list[str]]:
        """Getter for list of starting values of columns_values

        Args:
            headers (tuple[str, ...]): first row

        Returns:
            list[list[str]]: list of starting values of columns_values
        """
        return [[header] for header in headers]

    @classmethod
    def fill_columns_values(
        cls,
        data: Mapping,
        columns_values: list[list[str]],
    ) -> None:
        """Fill columns_values by values in storage

        Args:
            storage (dict[int, Product]): from what columns_values will be filled
            columns_values (list[list[str]]): what we fill
        """
        for key, value in data.items():
            row = value.get_cell_representation(str(key))

            if len(row) != len(columns_values):
                raise ValueError(
                    "The number of cells must match the number of headers"
                )

            for index, cell in enumerate(row):
                columns_values[index].append(str(cell))

    @classmethod
    def get_width_columns(
        cls, columns_values: list[list[str]]
    ) -> list[int]:
        """Getter for width of columns of str representation

        Args:
            columns_values (list[list[str]]): values of columns

        Returns:
            list[int]: list of widths of columns
        """
        return [
            max(len(value) for value in column)
            for column in columns_values
        ]

    @classmethod
    def get_row_str_representation(
        cls,
        row_index: int,
        columns_values: list[list[str]],
        width_columns: list[int],
    ) -> str:
        """Get row representation by str

        Args:
            first_row (int): first row of representation
            last_row (int): last row of representation
            columns_values (list[list[str]]): values of columns
            width_columns (list[int]): list of widths of columns

        Returns:
            str: row representation
        """
        row = cls.COLUMN_DELIMITER

        for index, column in enumerate(columns_values):
            row += f" {column[row_index]:<{width_columns[index]}} "
            row += cls.COLUMN_DELIMITER

        return row

    @classmethod
    def get_dashe_separator_row(
        cls, width_columns: list[int]
    ) -> str:
        """_summary_
    
        Args:
            columns_values (list[list[str]]): values of columns
            width_columns (list[int]): list of widths of columns
    
        Returns:
            str: dashe separator row
        """
        return (
            cls.COLUMN_DELIMITER
            + cls.COLUMN_DELIMITER.join(
                "-" * (width + 2) for width in width_columns
            )
            + cls.COLUMN_DELIMITER
        )

    @classmethod
    def render_table[K, V: CellRepresentable](
        cls, data: Mapping[K, V], headers: Sequence[str]
    ) -> str:
        """Render a mapping as a text table with data-sized columns.

        Every key-value pair of ``data`` becomes one row: the value is asked for
        its cells and receives the key, converted with ``str``, as the row
        label. Each column is made exactly as wide as the longest value it
        carries in this call (its header counted), so the columns line up when
        the string is printed to a terminal and no value is ever truncated.

        Args:
            data: The mapping to render.
            headers: The header label of each column, left to right.

        Returns:
            A multi-line string: a header row, a dashed separator row, then one
            row per pair of ``data``, in the order ``data`` iterates in. When
            ``data`` is empty only the header and separator rows are returned,
            sized to the header labels.

        Raises:
            ValueError: If the number of cells of a row differs from the number
                of headers.
        """
        columns_values = cls.get_columns_values(headers)
        
        cls.fill_columns_values(data, columns_values)

        width_columns = cls.get_width_columns(columns_values)

        rows = [
            cls.get_row_str_representation(
                row_index, columns_values, width_columns
            )
            for row_index in range(len(data) + 1)
        ]

        rows.insert(1, cls.get_dashe_separator_row(width_columns))

        return "\n".join(rows)
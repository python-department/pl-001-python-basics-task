"""Constants shared by the part7 modules."""

from typing import Final


# Column headers of the product store table, left to right. The cells of a row
# come from Product.get_cell_representation and follow the same order.
TABLE_HEADERS_PRODUCT: Final[tuple[str, ...]] = ("ID", "name", "price", "quantity")

# Column headers of the call statistics table, left to right. The cells of a row
# come from CallStat.get_cell_representation and follow the same order.
TABLE_HEADERS_STATS: Final[tuple[str, ...]] = (
    "command name",
    "success",
    "fails",
    "success rate",
)

JSON_INDENT: Final[int] = 4
FILE_ENCODING: Final[str] = "utf-8"
CELL_PADDING: Final[int] = 2

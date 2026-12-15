"""Constants shared by the part7 modules."""

from typing import Final


TABLE_HEADERS_PRODUCT: Final[tuple[str, ...]] = (
    "ID",
    "Name",
    "Price",
    "Quantity",
)

TABLE_HEADERS_STATS: Final[tuple[str, ...]] = (
    "Command",
    "Success",
    "Fail",
    "Success rate",
)

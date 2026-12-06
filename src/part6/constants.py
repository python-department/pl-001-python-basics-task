"""Constants shared by the part6 modules."""

from typing import Final


TABLE_HEADERS_PRODUCT: Final[tuple[str, ...]] = (
    "ID",
    "name",
    "price",
    "quantity",
)
TABLE_HEADERS_STATS: Final[tuple[str, ...]] = (
    "command name",
    "success",
    "fails",
    "success rate",
)

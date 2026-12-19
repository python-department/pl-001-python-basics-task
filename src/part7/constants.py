from typing import Final


TABLE_HEADERS_PRODUCT: Final[tuple[str, ...]] = (
    "id",
    "name",
    "price",
    "quantity",
)

TABLE_HEADERS_STATS: Final[tuple[str, ...]] = (
    "command",
    "success",
    "fails",
    "success rate",
)

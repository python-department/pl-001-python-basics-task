from decimal import ROUND_HALF_UP, Decimal
from typing import Final

from .decorators import FAILS_KEY, SUCCESS_KEY, Registry
from .storage import NAME_KEY, PRICE_KEY, QUANTITY_KEY, Product

PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final[Decimal] = Decimal(1).scaleb(-PRICE_PRECISION)

TABLE_HEADERS: Final[tuple[str, ...]] = ("ID", "name", "price", "quantity")
STATS_TABLE_HEADERS: Final[tuple[str, ...]] = (
    "command name",
    "success",
    "fails",
    "success rate",
)


def normalize_price(price: Decimal) -> Decimal:
    return price.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)


def normalize_product_name(name: str) -> str:
    return " ".join(name.split()).lower()


def _format_table(
    headers: tuple[str, ...], rows: list[tuple[str, ...]]
) -> str:
    widths: list[int] = [len(header) for header in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if len(cell) > widths[i]:
                widths[i] = len(cell)

    def format_row(cells: tuple[str, ...]) -> str:
        parts = [f" {cell.ljust(widths[i])} " for i, cell in enumerate(cells)]
        return "|" + "|".join(parts) + "|"

    lines = [format_row(headers)]
    lines.append("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    for row in rows:
        lines.append(format_row(row))

    return "\n".join(lines)


def get_storage_str_representation(storage: dict[int, Product]) -> str:
    rows: list[tuple[str, ...]] = []
    for product_id, product in storage.items():
        rows.append((
            str(product_id),
            str(product[NAME_KEY]),
            str(product[PRICE_KEY]),
            str(product[QUANTITY_KEY]),
        ))
    return _format_table(TABLE_HEADERS, rows)


def get_stats_str_representation(registry: Registry) -> str:
    rows: list[tuple[str, ...]] = []
    for command_name, stats in registry.items():
        success = stats[SUCCESS_KEY]
        fails = stats[FAILS_KEY]
        total = success + fails
        rate = (success / total * 100.0) if total else 0.0
        rows.append((
            command_name,
            str(success),
            str(fails),
            f"{rate:.2f}%",
        ))
    return _format_table(STATS_TABLE_HEADERS, rows)
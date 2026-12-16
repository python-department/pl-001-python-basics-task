"""Standalone helpers shared by the part5 storage and CRUD modules.

Normalisation:

* :func:`normalize_price` rounds a raw :class:`~decimal.Decimal` amount to
  the fixed number of fractional digits (:data:`PRICE_PRECISION`) that
  every stored price uses, keeping currency values free of binary
  floating-point error.
* :func:`normalize_product_name` strips surrounding whitespace from a
  product name, collapses every internal run of whitespace to a single
  space and lower-cases it, giving every stored name a single canonical
  form.

Presentation:

* :func:`get_storage_str_representation` renders the whole store as a
  text table meant to be printed to a terminal; each column is sized to
  the longest value it holds in that particular call.
* :func:`get_stats_str_representation` renders the call statistics gathered
  by :func:`~src.part5.decorators.collect_stats` as a table of the same
  look, with the success rate of every command as a percentage.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Final

from .decorators import FAILS_KEY, SUCCESS_KEY, Registry
from .storage import (
    NAME_KEY,
    PRICE_KEY,
    QUANTITY_KEY,
    Product,
)


# TODO: задайте число знаков после запятой и шаг квантования (используйте своё
# решение части 4)
PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final = Decimal(1).scaleb(-PRICE_PRECISION)


# TODO: задайте заголовки столбцов таблицы (используйте своё решение части 4)
TABLE_HEADERS: Final[tuple[str, ...]] = ("ID", "name", "price", "quantity")
# TODO: задайте заголовки столбцов таблицы статистики, см. TASK.md
STATS_TABLE_HEADERS: Final[tuple[str, ...]] = (
    "command name",
    "success",
    "fails",
    "success rate",
)


def normalize_price(price: Decimal) -> Decimal:
    """Round a price to the precision every stored record uses.

    Args:
        price: The raw price amount.

    Returns:
        ``price`` quantised to :data:`PRICE_PRECISION` fractional digits,
        with halves rounded up.
    """
    # TODO: реализуйте функцию (используйте своё решение части 4)
    return price.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)


def normalize_product_name(name: str) -> str:
    """Reduce a product name to the canonical form the store keeps.

    Args:
        name: The raw product name.

    Returns:
        ``name`` with every leading and trailing whitespace character
        removed, every internal run of whitespace (spaces, tabs and the
        like) collapsed to a single space, and the rest lower-cased. For
        example ``"abc    def\tghi\tjkl"`` becomes ``"abc def ghi jkl"``.
        The result is an empty string when ``name`` holds nothing but
        whitespace.
    """
    # TODO: реализуйте функцию (используйте своё решение части 4)
    return " ".join(name.split()).lower()


# TODO: при необходимости добавьте свои вспомогательные функции
def in_storage(
    product_id: int,
    storage: dict[int, Product],
) -> bool:
    if product_id not in storage:
        print(f"no product with id {product_id}")
        return False
    return True


def check_name(name: str) -> bool:
    if not name:
        print("product name must not be blank")
        return False
    return True


def is_name_available(
    name: str,
    product_names: set[str],
) -> bool:
    if name in product_names:
        print(f"product name '{name}' is already taken")
        return False
    return True


def make_table(headers: tuple[str, ...], rows: list[list[str]]) -> str:
    width = [len(header) for header in headers]
    for row in rows:
        for i, text in enumerate(row):
            width[i] = max(width[i], len(text))

    lines = []
    header_text = [f" {header:<{width[i]}} " for i, header in enumerate(headers)]
    lines.append("|" + "|".join(header_text) + "|")

    stop_line = ["-" * (w + 2) for w in width]
    lines.append("|" + "|".join(stop_line) + "|")

    for row in rows:
        texts = [f" {text:<{width[i]}} " for i, text in enumerate(row)]
        lines.append("|" + "|".join(texts) + "|")

    return "\n".join(lines)


def get_storage_str_representation(storage: dict[int, Product]) -> str:
    """Render the product store as a text table with data-sized columns.

    The table has the columns named by :data:`TABLE_HEADERS` -- id, name,
    price and quantity. Each column is made exactly as wide as the longest
    value it carries in this call (its header counted), so the columns
    line up when the string is printed to a terminal and no value is ever
    truncated.

    Args:
        storage: The product store to render.

    Returns:
        A multi-line string: a header row, a dashed separator row, then
        one row per product in ``storage``, in insertion order. When
        ``storage`` is empty only the header and separator rows are
        returned, sized to the header labels.
    """
    str_rows = []

    for product_id, item in storage.items():
        str_rows.append(
            [
                str(product_id),
                str(item[NAME_KEY]),
                str(item[PRICE_KEY]),
                str(item[QUANTITY_KEY]),
            ]
        )

    return make_table(TABLE_HEADERS, str_rows)


def get_stats_str_representation(registry: Registry) -> str:
    """Render the call statistics as a text table with data-sized columns.

    The table has the columns named by :data:`STATS_TABLE_HEADERS` -- command
    name, number of successful calls, number of failed calls and success
    rate. It is laid out like the one from
    :func:`get_storage_str_representation`: every column is as wide as the
    longest value it carries, its header counted.

    Args:
        registry: The statistics to render, a mapping of command name to the
            counters kept by :func:`~src.part5.decorators.collect_stats`.

    Returns:
        A multi-line string: a header row, a dashed separator row, then one
        row per registry entry in insertion order. When ``registry`` is
        empty only the header and separator rows are returned, sized to the
        header labels.
    """
    str_rows = []

    for command_name, stats in registry.items():
        success_count = stats[SUCCESS_KEY]
        fails_count = stats[FAILS_KEY]
        total_count = success_count + fails_count

        if total_count == 0:
            success_rate = 0.0
        else:
            success_rate = (success_count / total_count) * 100

        str_rows.append(
            [
                str(command_name),
                str(success_count),
                str(fails_count),
                f"{success_rate:.2f}%",
            ]
        )

    return make_table(STATS_TABLE_HEADERS, str_rows)

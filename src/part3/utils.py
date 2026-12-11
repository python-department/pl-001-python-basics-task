"""Standalone helpers shared by the part3 storage and CRUD modules.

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
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Final

from .storage import Product


# Number of fractional digits every stored price is rounded to.
# Quantisation step derived from PRICE_PRECISION, e.g. Decimal("0.01").
PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final = Decimal(1).scaleb(-PRICE_PRECISION)

# Column headers of the table produced by get_storage_str_representation,
# left to right. The width of each column is not fixed here -- it is
# measured per call from the data (see the function).
TABLE_HEADERS: Final[tuple[str, ...]] = ("ID", "name", "price", "quantity")


def normalize_price(price: Decimal) -> Decimal:
    """Round a price to the precision every stored record uses.

    Args:
        price: The raw price amount.

    Returns:
        ``price`` quantised to :data:`PRICE_PRECISION` fractional digits,
        with halves rounded up.
    """
    return price.quantize(PRICE_STEP, ROUND_HALF_UP)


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
    name_words = name.split()
    normalized_name = " ".join(name_words).lower()

    return normalized_name


def get_separator_str(storage_lengths: tuple[int, ...]) -> str:
    """Build the dashed row that separates the header from the data rows.

    Args:
        storage_lengths: The width of every column, left to right.

    Returns:
        A row of ``|``-separated runs of dashes, each run two characters
        longer than its column so that it also covers the cell padding.
    """
    return "|" + "|".join("-" * (length + 2) for length in storage_lengths) + "|"


def _pad_cell(cell: str, width: int) -> str:
    """Return ``cell`` left-aligned in a field of ``width`` plus its padding.

    Args:
        cell: The value to place in the column.
        width: The width of the column, never smaller than ``cell``.

    Returns:
        ``cell`` padded with spaces on the right, framed by one space on
        each side.
    """
    return f" {cell}{' ' * (width - len(cell))} "


def get_storage_str_representation(storage: list[Product]) -> str:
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
        one row per product in ``storage`` in list order. When ``storage``
        is empty only the header and separator rows are returned, sized to
        the header labels.
    """
    rows = [
        [str(product[column]) for column in range(len(TABLE_HEADERS))]
        for product in storage
    ]
    storage_lengths = [
        max([len(header), *(len(row[column]) for row in rows)])
        for column, header in enumerate(TABLE_HEADERS)
    ]

    def render_row(cells: list[str]) -> str:
        padded_cells = [
            _pad_cell(cell, width)
            for cell, width in zip(cells, storage_lengths, strict=True)
        ]
        return "|" + "|".join(padded_cells) + "|"

    lines = [render_row([*TABLE_HEADERS]), get_separator_str(tuple(storage_lengths))]
    lines.extend(render_row(row) for row in rows)

    return "\n".join(lines)

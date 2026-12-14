"""Model of a product with a normalised name and price."""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self


# Keys of the fields in the dictionaries a product is built from.
NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"

# Keys that a dictionary must carry to build a product.
REQUIRED_KEYS: Final[tuple[str, ...]] = (NAME_KEY, PRICE_KEY, QUANTITY_KEY)

# Number of fractional digits every stored price is rounded to.
PRICE_PRECISION: Final[int] = 2
# Quantisation step derived from PRICE_PRECISION.
PRICE_STEP: Final[Decimal] = Decimal(1).scaleb(-PRICE_PRECISION)


# Normalize Functions
def normalize_product_price(price: Decimal) -> Decimal:
    """Round a price to the precision every stored record uses.

    Args:
        price: The raw price amount.

    Returns:
        ``price`` quantised to :data:`PRICE_PRECISION` fractional digits,
        with halves rounded up.
    """
    return price.quantize(PRICE_STEP, ROUND_HALF_UP)


def is_correct_price(price: Decimal) -> bool:
    return price.is_finite() and price > 0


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


class Product:
    """A product record that only ever holds valid, normalised values.

    The name is non-empty and kept in its canonical form, the price is a
    positive amount rounded to :data:`PRICE_PRECISION` fractional digits and
    the quantity is not negative. Both the initial values and every later
    assignment are normalised and validated.
    """

    def __init__(self, name: str, price: Decimal, quantity: int) -> None:
        """Initialise the product.

        Args:
            name: The raw product name.
            price: The raw price amount.
            quantity: The number of items.

        Raises:
            ValueError: If any value is rejected by the property it is
                assigned to.
        """
        self.name = name
        self.price = price
        self.quantity = quantity

    def __str__(self) -> str:
        """Describe the product in one human-readable line.

        Returns:
            The fields in the form
            ``name: cordless drill, price: 89.90, quantity: 12``. The price
            has :data:`PRICE_PRECISION` fractional digits.
        """

        return f"name: {self.name}, price: {self.price}, quantity: {self.quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        """Build a product from a dictionary of its fields.

        Args:
            fields: A dictionary with the ``name``, ``price`` and ``quantity``
                keys (see :data:`NAME_KEY`, :data:`PRICE_KEY` and
                :data:`QUANTITY_KEY`). ``price`` is a
                :class:`~decimal.Decimal` amount, or a string holding one when
                ``json`` is true. Any other key is ignored and the dictionary
                is not modified.
            json: Whether ``fields`` is JSON-compatible, that is ``price`` is
                a string such as ``"89.90"``.

        Returns:
            A new product with the normalised values.

        Raises:
            KeyError: If one of the three keys is missing from ``fields``.
            decimal.InvalidOperation: If ``price`` is a string that is not a
                number.
            ValueError: If a value is rejected by the property it is assigned
                to.
        """
        for key in REQUIRED_KEYS:
            if key not in fields:
                raise KeyError(key)

        return cls(fields[NAME_KEY], Decimal(fields[PRICE_KEY]), fields[QUANTITY_KEY])

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        """Collect the fields of the product into a dictionary.

        Args:
            json: Whether to make the dictionary JSON-compatible by writing
                ``price`` as a string, such as ``"89.90"``.

        Returns:
            A new dictionary with the ``name``, ``price`` and ``quantity`` keys
            (see :data:`NAME_KEY`, :data:`PRICE_KEY` and :data:`QUANTITY_KEY`),
            where ``price`` is a :class:`~decimal.Decimal` amount, or a string
            when ``json`` is true.
        """
        price: Decimal | str = self.price

        if json:
            price = str(price)

        return {NAME_KEY: self.name, PRICE_KEY: price, QUANTITY_KEY: self.quantity}

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        """Build a new product from this one with some fields replaced.

        Args:
            fields: A dictionary with any of the ``name``, ``price`` and
                ``quantity`` keys (see :data:`NAME_KEY`, :data:`PRICE_KEY` and
                :data:`QUANTITY_KEY`). ``price`` is a
                :class:`~decimal.Decimal` amount. Any other key is ignored and
                the dictionary is not modified.

        Returns:
            A new product that takes each value from ``fields``, normalised,
            and the values of the missing keys from this product. This product
            is not changed.

        Raises:
            ValueError: If a value is rejected by the property it is assigned
                to.
        """
        new_name = fields.get(NAME_KEY, self.name)
        new_price = fields.get(PRICE_KEY, self.price)
        new_quantity = fields.get(QUANTITY_KEY, self.quantity)

        return type(self)(new_name, new_price, new_quantity)

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        """Return the cell strings for one product row, left to right.

        Args:
            cell_id: The label of the row, such as the identifier the product
                is stored under.

        Returns:
            ``[cell_id, name, price, quantity]`` with every value rendered to
            ``str``. The price has :data:`PRICE_PRECISION` fractional digits.
        """

        return [cell_id, self.name, str(self.price), str(self.quantity)]

    @property
    def name(self) -> str:
        """The product name in its canonical form.

        An assigned name loses its leading and trailing whitespace, has every
        internal run of whitespace collapsed to a single space and is
        lower-cased.

        Raises:
            ValueError: On assignment of a name that is empty or holds nothing
                but whitespace; the previous name is kept.
        """

        return self._name

    @name.setter
    def name(self, value: str) -> None:
        normalized_name = normalize_product_name(value)
        if not normalized_name:
            raise ValueError("A product name cannot be empty or blank")

        self._name = normalized_name

    @property
    def price(self) -> Decimal:
        """The price of one item.

        An assigned price is rounded to :data:`PRICE_PRECISION` fractional
        digits, with halves rounded up.

        Raises:
            ValueError: On assignment of a price that is not a finite positive
                number, either as passed or after rounding; the previous price
                is kept.
        """
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        normalized_price = value

        if is_correct_price(value):
            normalized_price = normalize_product_price(value)

        if not is_correct_price(normalized_price):
            raise ValueError(f"A price must be a positive number, got {value}")

        self._price = normalized_price

    @property
    def quantity(self) -> int:
        """The number of items.

        Raises:
            ValueError: On assignment of a negative number; the previous
                quantity is kept.
        """
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")

        self._quantity = value

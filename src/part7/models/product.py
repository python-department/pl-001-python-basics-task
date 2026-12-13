"""Model of a product with a normalised name and price."""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from re import sub
from typing import Any, Final, Self


# Keys of the fields in the dictionaries a product is built from.
NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"

# Number of fractional digits every stored price is rounded to.
PRICE_PRECISION: Final[int] = 2
# Quantisation step derived from PRICE_PRECISION.
PRICE_STEP: Final[Decimal] = Decimal(1).scaleb(-PRICE_PRECISION)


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
                :class:`~decimal.Decimal` amount, or a string holding a decimal
                number when ``json`` is true. Any other key is ignored and the
                dictionary is not modified.
            json: Whether ``fields`` is in the JSON-compatible form, so that
                ``price`` has to be converted to
                :class:`~decimal.Decimal`.

        Returns:
            A new product with the normalised values.

        Raises:
            KeyError: If one of the three keys is missing from ``fields``.
            decimal.InvalidOperation: If ``json`` is true and the price string
                is not a number.
            ValueError: If a value is rejected by the property it is assigned
                to.
        """

        return cls(
            fields[NAME_KEY],
            Decimal(fields[PRICE_KEY]) if json else fields[PRICE_KEY],
            fields[QUANTITY_KEY],
        )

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
        return {
            NAME_KEY: self.name,
            PRICE_KEY: str(self.price) if json else self.price,
            QUANTITY_KEY: self.quantity,
        }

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
        name: str = fields.get(NAME_KEY, self.name)
        price: Decimal = fields.get(PRICE_KEY, self.price)
        quantity: int = fields.get(QUANTITY_KEY, self.quantity)

        return type(self)(name, price, quantity)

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
        self._name = self._normalize_name(value)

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
        self._price = self._normalize_price(value)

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
        self._quantity = self._check_quantity(value)

    @staticmethod
    def _normalize_name(name: str) -> str:
        name = sub(r"\s+", " ", name.strip()).lower()
        if not name:
            raise ValueError("A product name cannot be empty or blank")
        return name

    @staticmethod
    def _coerce_price(value: object) -> Decimal:
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    @staticmethod
    def _check_price(price: Decimal) -> None:
        if not price.is_finite() or price <= 0:
            raise ValueError(f"A price must be a positive number, got {price}")

    @staticmethod
    def _normalize_price(value: object) -> Decimal:
        price: Decimal = Product._coerce_price(value)
        Product._check_price(price)

        price = price.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)
        Product._check_price(price)

        return price

    @staticmethod
    def _check_quantity(quantity: int) -> int:
        if quantity < 0:
            raise ValueError(f"A quantity cannot be negative, got {quantity}")
        return quantity

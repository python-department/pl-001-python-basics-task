"""Model of a product with a normalised name and price."""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self


# TODO: замените заглушки на корректные значения, см. TASK.md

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
        # TODO: реализуйте функцию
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
        # TODO: реализуйте функцию
        return (
            f"name: {self.name}, price: {self.price:.{PRICE_PRECISION}f}, "
            f"quantity: {self.quantity}"
        )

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
        # TODO: реализуйте функцию
        name = fields[NAME_KEY]
        price = fields[PRICE_KEY]
        quantity = fields[QUANTITY_KEY]
        if json:
            price = Decimal(price)
        return cls(name, price, quantity)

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
        # TODO: реализуйте функцию
        price: Decimal | str
        if json:
            price = f"{self.price:.{PRICE_PRECISION}f}"
        else:
            price = self.price
        return {
            NAME_KEY: self.name,
            PRICE_KEY: price,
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
        # TODO: реализуйте функцию
        return type(self)(
            fields.get(NAME_KEY, self.name),
            fields.get(PRICE_KEY, self.price),
            fields.get(QUANTITY_KEY, self.quantity),
        )

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        """Return the cell strings for one product row, left to right.

        Args:
            cell_id: The label of the row, such as the identifier the product
                is stored under.

        Returns:
            ``[cell_id, name, price, quantity]`` with every value rendered to
            ``str``. The price has :data:`PRICE_PRECISION` fractional digits.
        """
        # TODO: реализуйте функцию
        return (
            str(cell_id),
            self.name,
            f"{self.price:.{PRICE_PRECISION}f}",
            str(self.quantity),
        )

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
        # TODO: реализуйте функцию
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        # TODO: реализуйте функцию
        normalized_name = " ".join(value.split()).lower()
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
        # TODO: реализуйте функцию
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        # TODO: реализуйте функцию
        if not value.is_finite() or value <= 0:
            raise ValueError(f"A price must be a positive number, got {value}")
        rounded_price = value.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)
        if rounded_price <= 0:
            raise ValueError(f"A price must be a positive number, got {rounded_price}")
        self._price = rounded_price

    @property
    def quantity(self) -> int:
        """The number of items.

        Raises:
            ValueError: On assignment of a negative number; the previous
                quantity is kept.
        """
        # TODO: реализуйте функцию
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        # TODO: реализуйте функцию
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")
        self._quantity = value

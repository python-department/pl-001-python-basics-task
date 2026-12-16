"""Model of a product with a normalised name and price."""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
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
        self.name = name
        self.price = price
        self.quantity = quantity

    def __str__(self) -> str:
        return f"name: {self.name}, price: {self.price}, quantity: {self.quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        name = fields[NAME_KEY]
        price = fields[PRICE_KEY]
        quantity = fields[QUANTITY_KEY]
        if json:
            if not isinstance(price, str):
                raise ValueError
            price = Decimal(price)
        return cls(name, price, quantity)

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        return {
            NAME_KEY: self.name,
            PRICE_KEY: str(self.price) if json else self.price,
            QUANTITY_KEY: self.quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        return type(self)(
            fields.get(NAME_KEY, self.name),
            fields.get(PRICE_KEY, self.price),
            fields.get(QUANTITY_KEY, self.quantity),
        )

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [cell_id, self.name, str(self.price), str(self.quantity)]

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        new_name = " ".join(value.split()).lower()
        if not new_name:
            raise ValueError("A product name cannot be empty or blank")
        self._name = new_name

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        if not value.is_finite() or value <= 0:
            raise ValueError(f"A price must be a positive number, got {value}")
        new_price = value.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)
        if new_price <= 0:
            raise ValueError(f"A price must be a positive number, got {new_price}")

        self._price = new_price

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if type(value) is not int:
            raise ValueError
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")
        self._quantity = value

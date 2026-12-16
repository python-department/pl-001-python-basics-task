"""Model of a product with a normalised name and price."""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self


NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"


PRICE_PRECISION: Final[int] = 2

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
        return f"name: {self._name}, price: {self._price}, quantity: {self._quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        if json:
            return cls(
                fields[NAME_KEY], Decimal(fields[PRICE_KEY]), fields[QUANTITY_KEY]
            )
        return cls(fields[NAME_KEY], fields[PRICE_KEY], fields[QUANTITY_KEY])

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        if json:
            return {
                NAME_KEY: self._name,
                PRICE_KEY: str(self._price),
                QUANTITY_KEY: self._quantity,
            }
        return {
            NAME_KEY: self._name,
            PRICE_KEY: self._price,
            QUANTITY_KEY: self._quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        new_name, new_price, new_quantity = (
            fields.get(NAME_KEY, self._name),
            fields.get(PRICE_KEY, self._price),
            fields.get(QUANTITY_KEY, self._quantity),
        )

        return type(self)(new_name, new_price, new_quantity)

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [cell_id, self.name, str(self.price), str(self.quantity)]

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        correct_name = " ".join([word.lower() for word in value.split()])
        if not correct_name:
            raise ValueError("A product name cannot be empty or blank")
        self._name = correct_name

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        if not value.is_finite():
            raise ValueError(f"A price must be a positive number, got {value}")
        if value <= 0:
            raise ValueError(f"A price must be a positive number, got {value}")
        correct_value = value.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)
        if correct_value <= 0:
            raise ValueError(f"A price must be a positive number, got {correct_value}")
        self._price = correct_value

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")

        self._quantity = value

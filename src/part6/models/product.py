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
    def __init__(self, name: str, price: Decimal, quantity: int) -> None:
        self.name = name
        self.price = price
        self.quantity = quantity

    def __str__(self) -> str:

        return f"name: {self._name}, price: {self._price}, quantity: {self._quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any]) -> Self:
        return cls(fields[NAME_KEY], fields[PRICE_KEY], fields[QUANTITY_KEY])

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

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
        self._name = ""
        self.name = name
        self._price = Decimal(0)
        self.price = price
        self._quantity = 0
        self.quantity = quantity

    def __str__(self) -> str:
        return f"name: {self.name}, price: {self.price}, quantity: {self.quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any]) -> Self:
        if (
            NAME_KEY not in fields
            or PRICE_KEY not in fields
            or QUANTITY_KEY not in fields
        ):
            raise KeyError
        return cls(fields[NAME_KEY], fields[PRICE_KEY], fields[QUANTITY_KEY])

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        name = fields.get(NAME_KEY, self.name)
        price = fields.get(PRICE_KEY, self.price)
        quantity = fields.get(QUANTITY_KEY, self.quantity)
        return type(self)(name, price, quantity)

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
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")
        self._quantity = value

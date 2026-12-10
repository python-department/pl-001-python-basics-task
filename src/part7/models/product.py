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
        return (
            f"name: {self._name}, price: {self._price:.2f}, quantity: {self._quantity}"
        )

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        price = fields[PRICE_KEY]
        if json:
            price = Decimal(price)
        return cls(fields[NAME_KEY], price, fields[QUANTITY_KEY])

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        price: Decimal | str = self._price
        if json:
            price = f"{self._price:.2f}"
        return {
            NAME_KEY: self._name,
            PRICE_KEY: price,
            QUANTITY_KEY: self._quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        return type(self)(
            fields.get(NAME_KEY, self._name),
            fields.get(PRICE_KEY, self._price),
            fields.get(QUANTITY_KEY, self._quantity),
        )

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [
            cell_id,
            self._name,
            f"{self._price:.2f}",
            str(self._quantity),
        ]

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        normalized = " ".join(value.split()).lower()
        if not normalized:
            raise ValueError("A product name cannot be empty or blank")
        self._name = normalized

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        if not isinstance(value, Decimal):
            value = Decimal(str(value))
        if not value.is_finite() or value <= 0:
            raise ValueError(f"A price must be a positive number, got {value}")
        rounded = value.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)
        if rounded <= 0:
            raise ValueError(f"A price must be a positive number, got {rounded}")
        self._price = rounded

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")
        self._quantity = value

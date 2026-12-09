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
        return f"name: {self.name}, price: {self.price:.2f}, quantity: {self.quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any]) -> Self:
        return cls(
            fields[NAME_KEY],
            fields[PRICE_KEY],
            fields[QUANTITY_KEY],
        )

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        return type(self)(
            fields.get(NAME_KEY, self.name),
            fields.get(PRICE_KEY, self.price),
            fields.get(QUANTITY_KEY, self.quantity),
        )

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [
            cell_id,
            self.name,
            f"{self.price:.2f}",
            str(self.quantity),
        ]

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        value = " ".join(value.split()).lower()

        if not value:
            raise ValueError("A product name cannot be empty or blank")

        self._name = value

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        value = Decimal(value)

        if not value.is_finite() or value <= 0:
            raise ValueError(f"A price must be a positive number, got {value}")

        value = value.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)

        if value <= 0:
            raise ValueError(f"A price must be a positive number, got {value}")

        self._price = value

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")

        self._quantity = value

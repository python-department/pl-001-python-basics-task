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

    def _format_price(self) -> str:
        return f"{self.price:.{PRICE_PRECISION}f}"

    def __str__(self) -> str:
        return (
            f"{NAME_KEY}: {self.name}, "
            f"{PRICE_KEY}: {self._format_price()}, "
            f"{QUANTITY_KEY}: {self.quantity}"
        )

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        name = fields[NAME_KEY]
        price = fields[PRICE_KEY]
        quantity = fields[QUANTITY_KEY]

        if json:
            price = Decimal(price)

        return cls(name, price, quantity)

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        return {
            NAME_KEY: self.name,
            PRICE_KEY: self._format_price() if json else self.price,
            QUANTITY_KEY: self.quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        return type(self).from_dict(self.to_dict() | fields)

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [
            cell_id,
            self.name,
            self._format_price(),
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

    @staticmethod
    def _validate_price(value: Decimal) -> None:
        if not value.is_finite() or value <= 0:
            raise ValueError(f"A price must be a positive number, got {value}")

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        value = Decimal(value)
        self._validate_price(value)

        value = value.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)
        self._validate_price(value)

        self._price = value

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")

        self._quantity = value

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self


NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"

PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final[Decimal] = Decimal(10) ** (-PRICE_PRECISION)


def normalize_price(price: Decimal) -> Decimal:
    return price.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)


def check_price(price: Decimal) -> None:
    if not price.is_finite() or price <= 0:
        raise ValueError(f"A price must be a positive number, got {price}")


class Product:
    def __init__(self, name: str, price: Decimal, quantity: int) -> None:
        self.name = name
        self.price = price
        self.quantity = quantity

    def __str__(self) -> str:
        return f"name: {self.name}, price: {self.price:.2f}, quantity: {self.quantity}"

    @classmethod
    def from_dict(
        cls,
        fields: dict[str, Any],
        json: bool = False,
    ) -> Self:
        if NAME_KEY not in fields:
            raise KeyError(NAME_KEY)

        if PRICE_KEY not in fields:
            raise KeyError(PRICE_KEY)

        if QUANTITY_KEY not in fields:
            raise KeyError(QUANTITY_KEY)

        price = Decimal(fields[PRICE_KEY]) if json else fields[PRICE_KEY]

        return cls(
            fields[NAME_KEY],
            price,
            fields[QUANTITY_KEY],
        )

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        price = f"{self.price:.2f}" if json else self.price

        return {
            NAME_KEY: self.name,
            PRICE_KEY: price,
            QUANTITY_KEY: self.quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        return type(self)(
            fields.get(NAME_KEY, self.name),
            fields.get(PRICE_KEY, self.price),
            fields.get(QUANTITY_KEY, self.quantity),
        )

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return (
            str(cell_id),
            self.name,
            f"{self.price}",
            str(self.quantity),
        )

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
        check_price(value)
        normalized_value = normalize_price(value)
        check_price(normalized_value)
        self._price = normalized_value

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")

        self._quantity = value

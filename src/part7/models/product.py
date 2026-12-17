from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self


NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"

PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final[Decimal] = Decimal("0.01")


def normalize_price(price: Decimal) -> Decimal:
    return Decimal(price).quantize(PRICE_STEP, rounding=ROUND_HALF_UP)


def normalize_product_name(name: str) -> str:
    rename = (" ".join(name.split())).lower()
    return rename


class Product:
    def __init__(self, name: str, price: Decimal, quantity: int) -> None:
        self.name = name
        self.price = price
        self.quantity = quantity

    def __str__(self) -> str:
        return f"name: {self.name}, price: {self.price:.2f}, quantity: {self.quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        keys = (NAME_KEY, PRICE_KEY, QUANTITY_KEY)
        if not (all(key in fields for key in keys)):
            raise KeyError

        if json:
            norm_price = normalize_price(fields[PRICE_KEY])
        else:
            norm_price = fields[PRICE_KEY]

        return cls(
            name=fields[NAME_KEY],
            price=norm_price,
            quantity=fields[QUANTITY_KEY],
        )

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        if json:
            norm_price: Any = f"{self.price:.2f}"
        else:
            norm_price = Decimal(self.price)

        return {NAME_KEY: self.name, PRICE_KEY: norm_price, QUANTITY_KEY: self.quantity}

    def get_merged_data(self, fields: dict[str, Any]) -> Self:

        n_name = fields.get(NAME_KEY, self.name)
        n_price = fields.get(PRICE_KEY, self.price)
        n_quantity = fields.get(QUANTITY_KEY, self.quantity)

        return self.__class__(name=n_name, price=n_price, quantity=n_quantity)

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [cell_id, self.name, f"{self.price:.2f}", str(self.quantity)]

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        re_name = normalize_product_name(value)
        if not re_name:
            raise ValueError("A product name cannot be empty or blank")
        self._name = re_name

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        if not (value.is_finite() and value > 0):
            raise ValueError(f"A price must be a positive number, got {value}")

        re_price = normalize_price(value)
        if not re_price > 0:
            raise ValueError(f"A price must be a positive number, got {re_price}")

        self._price = re_price

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")
        self._quantity = value

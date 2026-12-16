"""Model of a product with a normalised name and price."""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self, cast


NAME_KEY: Final = "name"
PRICE_KEY: Final = "price"
QUANTITY_KEY: Final = "quantity"
KEYS: Final = (NAME_KEY, PRICE_KEY, QUANTITY_KEY)

PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final[Decimal] = Decimal("0.01")


def normalize_price(price: Decimal) -> Decimal:
    return price.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)


def normalize_product_name(name: str) -> str:
    normalized_name = " ".join(name.split()).lower()
    return normalized_name


class Product:
    def __init__(self, name: str, price: Decimal, quantity: int) -> None:
        self.name = name
        self.price = price
        self.quantity = quantity

    def __str__(self) -> str:
        return f"name: {self.name}, price: {self.price}, quantity: {self.quantity}"

    @staticmethod
    def _casted_parameters(dic: dict[str, Any]) -> tuple[str, Decimal, int]:
        return (
            cast(str, dic[NAME_KEY]),
            cast(Decimal, dic[PRICE_KEY]),
            cast(int, dic[QUANTITY_KEY]),
        )

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        if any(k not in fields for k in KEYS):
            raise KeyError

        parameters = dict(fields)

        if json:
            parameters[PRICE_KEY] = Decimal(parameters[PRICE_KEY])

        return cls(*cls._casted_parameters(parameters))

    def to_dict(self, json: bool = False) -> dict[str, Any]:

        price: Decimal | str = (
            f"{self._price:.{PRICE_PRECISION}f}" if json else self._price
        )

        return {
            NAME_KEY: self._name,
            PRICE_KEY: price,
            QUANTITY_KEY: self._quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        parameters = {
            NAME_KEY: self._name,
            PRICE_KEY: self._price,
            QUANTITY_KEY: self._quantity,
        }
        for k in KEYS:
            if k in fields:
                parameters[k] = fields[k]

        return type(self)(*self._casted_parameters(parameters))

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [cell_id, self._name, str(self._price), str(self._quantity)]

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        normalized_name = normalize_product_name(value)
        if not normalized_name:
            raise ValueError("A product name cannot be empty or blank")
        self._name = normalized_name

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        if (not value.is_finite()) or (value <= 0):
            raise ValueError(f"A price must be a positive number, got {value}")
        normalized_price = normalize_price(value)
        if not normalized_price:
            raise ValueError(
                f"A price must be a positive number, got {normalized_price}"
            )
        self._price = normalized_price

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")
        self._quantity = value

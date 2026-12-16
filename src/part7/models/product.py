from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self


NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"

PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final[Decimal] = Decimal(10) ** -PRICE_PRECISION


def normalize_price(price: Decimal) -> Decimal:
    return price.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)


def normalize_product_name(name: str) -> str:
    return (" ".join(name.split())).lower()


class Product:
    def __init__(self, name: str, price: Decimal, quantity: int) -> None:
        self.name = name
        self.price = price
        self.quantity = quantity

    def __str__(self) -> str:
        return f"name: {self._name}, price: {self._price}, quantity: {self._quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> Self:
        if (
            NAME_KEY not in fields
            or PRICE_KEY not in fields
            or QUANTITY_KEY not in fields
        ):
            raise KeyError

        if not json and isinstance(fields[PRICE_KEY], str):
            raise ValueError

        if json and not isinstance(fields[PRICE_KEY], str):
            raise ValueError

        return cls(
            fields[NAME_KEY],
            Decimal(fields[PRICE_KEY]),
            int(fields[QUANTITY_KEY]),
        )

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        if json:
            return {
                NAME_KEY: self._name,
                PRICE_KEY: str(normalize_price(self._price)),
                QUANTITY_KEY: self._quantity,
            }
        return {
            NAME_KEY: self._name,
            PRICE_KEY: self._price,
            QUANTITY_KEY: self._quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> Self:
        name = fields.get(NAME_KEY, self._name)

        if PRICE_KEY not in fields:
            price = self._price
        else:
            price = Decimal(fields[PRICE_KEY])

        if QUANTITY_KEY not in fields:
            quantity = self._quantity
        else:
            quantity = int(fields[QUANTITY_KEY])

        return type(self)(name, price, quantity)

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return (cell_id, self._name, str(self._price), str(self._quantity))

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, new_name: str) -> None:
        new_name = normalize_product_name(new_name)
        if not new_name:
            raise ValueError("A product name cannot be empty or blank")
        self._name = new_name

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, new_price: Decimal) -> None:
        if new_price > 0 and new_price.is_finite():
            new_price = normalize_price(new_price)
            if new_price > 0 and new_price.is_finite():
                self._price = new_price
                return

        raise ValueError(f"A price must be a positive number, got {new_price}")

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, new_quantity: int) -> None:
        if new_quantity < 0:
            raise ValueError(f"A quantity cannot be negative, got {new_quantity}")
        self._quantity = new_quantity

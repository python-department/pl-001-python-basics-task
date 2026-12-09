from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Self


NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"

PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final[Decimal] = Decimal("0.01")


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
    def from_dict(cls, fields: dict[str, Any]) -> Self:
        if "name" not in fields or "price" not in fields or "quantity" not in fields:
            raise KeyError
        return cls(
            fields[NAME_KEY],
            Decimal(fields[PRICE_KEY]),
            int(fields[QUANTITY_KEY]),
        )

    def get_merged_data(self, fields: dict[str, Any]) -> Self:  # fignya
        name = fields.get("name", self._name)

        if "price" not in fields:
            price = self._price
        else:
            price = Decimal(fields["price"])
        if "quantity" not in fields:
            quantity = self._quantity
        else:
            quantity = int(fields["quantity"])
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
            else:
                raise ValueError(f"A price must be a positive number, got {new_price}")
        else:  # Как исправить?
            raise ValueError(f"A price must be a positive number, got {new_price}")

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, new_quantity: int) -> None:
        if new_quantity < 0:
            raise ValueError(f"A quantity cannot be negative, got {new_quantity}")
        self._quantity = new_quantity

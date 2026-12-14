from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, cast


NAME_KEY: Final[str] = "name"
PRICE_KEY: Final[str] = "price"
QUANTITY_KEY: Final[str] = "quantity"

PRICE_PRECISION: Final[int] = 2
PRICE_STEP: Final[Decimal] = Decimal("0.01")

PRODUCT_KEYS: Final[tuple[str, ...]] = (NAME_KEY, PRICE_KEY, QUANTITY_KEY)


def normalize_price(price: Decimal) -> Decimal:
    if not price.is_finite() or price <= 0:
        raise ValueError(f"A price must be a positive number, got {price}")

    rounded_price = price.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)

    if rounded_price <= 0:
        raise ValueError(f"A price must be a positive number, got {rounded_price}")

    return Decimal(rounded_price)


def normalize_product_name(name: str) -> str:
    return " ".join(name.lower().split())


class Product:
    def __init__(self, name: str, price: Decimal, quantity: int) -> None:
        self.name = name
        self.price = price
        self.quantity = quantity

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
        self._price = normalize_price(value)

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(f"A quantity cannot be negative, got {value}")
        self._quantity = value

    def __str__(self) -> str:
        return f"name: {self.name}, price: {self.price:.2f}, quantity: {self.quantity}"

    @classmethod
    def from_dict(cls, fields: dict[str, Any], json: bool = False) -> "Product":
        for key in PRODUCT_KEYS:
            if key not in fields:
                raise KeyError(key)

        price = fields[PRICE_KEY]
        if json:
            price = Decimal(price)

        return cls(
            fields[NAME_KEY],
            price,
            fields[QUANTITY_KEY],
        )

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        price: Any = self.price
        if json:
            price = f"{self.price:.{PRICE_PRECISION}f}"
        return {
            NAME_KEY: self.name,
            PRICE_KEY: price,
            QUANTITY_KEY: self.quantity,
        }

    def get_merged_data(self, fields: dict[str, Any]) -> "Product":
        merged = self.to_dict()
        for key in PRODUCT_KEYS:
            if key in fields:
                merged[key] = fields[key]
        return Product(
            cast(str, merged[NAME_KEY]),
            cast(Decimal, merged[PRICE_KEY]),
            cast(int, merged[QUANTITY_KEY]),
        )

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return (
            cell_id,
            self.name,
            f"{self.price:.{PRICE_PRECISION}f}",
            str(self.quantity),
        )

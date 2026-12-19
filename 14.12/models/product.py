from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Final, Sequence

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

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        normalized = " ".join(value.split()).lower()
        if not normalized:
            raise ValueError(
                "A product name cannot be empty or blank."
            )
        self._name = normalized

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        if not isinstance(value, Decimal):
            value = Decimal(value)

        if not value.is_finite() or value <= 0:
            raise ValueError(
                f"A price must be a positive number, got {value}"
            )

        rounded = value.quantize(PRICE_STEP, rounding=ROUND_HALF_UP)

        if rounded <= 0:
            raise ValueError(
                f"A price must be a positive number, got {rounded}"
            )

        self._price = rounded

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if value < 0:
            raise ValueError(
                f"A quantity cannot be negative, got {value}"
            )
        self._quantity = value

    def __str__(self) -> str:
        return (
            f"name: {self.name}, price: {self.price}, "
            f"quantity: {self.quantity}"
        )

    @classmethod
    def from_dict(
        cls,
        fields: dict[str, Any],
        json: bool = False,
    ) -> "Product":
        for key in (NAME_KEY, PRICE_KEY, QUANTITY_KEY):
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

    def get_merged_data(self, fields: dict[str, Any]) -> "Product":
        return Product(
            fields.get(NAME_KEY, self.name),
            fields.get(PRICE_KEY, self.price),
            fields.get(QUANTITY_KEY, self.quantity),
        )

    def to_dict(self, json: bool = False) -> dict[str, Any]:
        price = str(self.price) if json else self.price
        return {
            NAME_KEY: self.name,
            PRICE_KEY: price,
            QUANTITY_KEY: self.quantity,
        }

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return (
            cell_id,
            self.name,
            str(self.price),
            str(self.quantity),
        )
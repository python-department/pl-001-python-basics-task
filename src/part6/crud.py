import copy
from collections.abc import Callable
from typing import Any, cast

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


_stats_registry: Registry = {}


class ProductCrud:
    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        self._id_to_product: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

        self._id_generator: Callable[[], int] = cast(
            Callable[[], int],
            id_generator if id_generator is not None else get_snowflake_id_generator(),
        )

    @property
    def id_to_product(self) -> dict[int, Product]:
        return copy.deepcopy(self._id_to_product)

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(_stats_registry)

    @collect_stats(Command.CREATE, _stats_registry, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)

        if product.name in self._name_to_id:
            raise KeyError(f"product name '{product.name}' is already taken")

        product_id = self._id_generator()

        self._id_to_product[product_id] = product
        self._name_to_id[product.name] = product_id

        return product_id

    @collect_stats(Command.READ, _stats_registry, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        return self._id_to_product[product_id]

    @collect_stats(Command.UPDATE, _stats_registry, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        current = self._id_to_product[product_id]
        new_product = current.get_merged_data(fields)

        old_name = current.name
        new_name = new_product.name
        if new_name in self._name_to_id and self._name_to_id[new_name] != product_id:
            raise KeyError(f"product name '{new_name}' is already taken")

        if new_name != old_name:
            del self._name_to_id[old_name]
            self._name_to_id[new_name] = product_id

        self._id_to_product[product_id] = new_product

        return new_product

    @collect_stats(Command.DELETE, _stats_registry, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        product = self._id_to_product[product_id]

        del self._id_to_product[product_id]
        del self._name_to_id[product.name]

        return product_id

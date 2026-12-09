import copy
from collections.abc import Callable
from typing import Any, ClassVar

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


class ProductCrud:
    _stats_registry: ClassVar[Registry] = {}

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        self._id_to_product: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

        if id_generator is None:
            self._id_generator = get_snowflake_id_generator()
        else:
            self._id_generator = id_generator

    @property
    def id_to_product(self) -> dict[int, Product]:
        return copy.deepcopy(self._id_to_product)

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(self._stats_registry)

    @collect_stats(Command.CREATE, _stats_registry, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)

        if product.name in self._name_to_id:
            raise KeyError(f"product name '{product.name}' is already taken")

        new_id = self._id_generator()

        self._id_to_product[new_id] = product
        self._name_to_id[product.name] = new_id

        return new_id

    @collect_stats(Command.READ, _stats_registry, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")
        return self._id_to_product[product_id]

    @collect_stats(Command.UPDATE, _stats_registry, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        old_product = self._id_to_product[product_id]
        new_product = old_product.get_merged_data(fields)

        if (
            new_product.name != old_product.name
            and new_product.name in self._name_to_id
        ):
            raise KeyError(f"product name '{new_product.name}' is already taken")

        self._id_to_product[product_id] = new_product

        if new_product.name != old_product.name:
            del self._name_to_id[old_product.name]
            self._name_to_id[new_product.name] = product_id

        return new_product

    @collect_stats(Command.DELETE, _stats_registry, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        product = self._id_to_product.pop(product_id)
        del self._name_to_id[product.name]

        return product_id

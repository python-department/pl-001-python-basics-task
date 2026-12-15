from collections.abc import Callable
from copy import deepcopy
from typing import Any, ClassVar

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


class ProductCrud:
    _stats: ClassVar[Registry] = {}

    def __init__(
        self,
        id_generator: Callable[[], int] | None = None,
    ) -> None:

        self._storage: dict[int, Product] = {}
        self._product_names: set[str] = set()

        if id_generator is None:
            self._id_generator = get_snowflake_id_generator()
        else:
            self._id_generator = id_generator

    @property
    def id_to_product(self) -> dict[int, Product]:
        return deepcopy(self._storage)

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(self._stats)

    @collect_stats(Command.CREATE, _stats, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:

        product = Product.from_dict(fields)

        if product.name in self._product_names:
            raise KeyError(f"product name '{product.name}' is already taken")

        product_id = self._id_generator()

        self._storage[product_id] = product
        self._product_names.add(product.name)

        return product_id

    @collect_stats(Command.READ, _stats, (KeyError,))
    def read_product(self, product_id: int) -> Product:

        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        return self._storage[product_id]

    @collect_stats(Command.UPDATE, _stats, (ValueError, KeyError))
    def update_product(
        self,
        product_id: int,
        fields: dict[str, Any],
    ) -> Product:

        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        old_product = self._storage[product_id]
        new_product = old_product.get_merged_data(fields)

        if new_product.name != old_product.name:
            if new_product.name in self._product_names:
                raise KeyError(f"product name '{new_product.name}' is already taken")

            self._product_names.remove(old_product.name)
            self._product_names.add(new_product.name)

        self._storage[product_id] = new_product

        return new_product

    @collect_stats(Command.DELETE, _stats, (KeyError,))
    def delete_product(self, product_id: int) -> int:

        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        product = self._storage.pop(product_id)
        self._product_names.remove(product.name)

        return product_id

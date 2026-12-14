"""Create/read/update/delete operations over an in-memory product store."""

from collections.abc import Callable, Iterable, Iterator
from copy import deepcopy
from typing import Any, Final, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


class ProductCrud:
    """An in-memory product store with create/read/update/delete operations."""

    _stats_registry: Final[Registry] = {}

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        self._id_generator: Callable[[], int] = (
            id_generator if id_generator is not None else get_snowflake_id_generator()
        )
        self._storage: dict[int, Product] = {}
        self._product_names: set[str] = set()

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        store = cls()
        for product_id, product in pairs:
            if product_id in store._storage:
                raise KeyError(f"product id {product_id} is already taken")
            if product.name in store._product_names:
                raise KeyError(f"product name '{product.name}' is already taken")
            store._storage[product_id] = product
            store._product_names.add(product.name)
        return store

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._storage.items())

    def __len__(self) -> int:
        return len(self._storage)

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(self._stats_registry)

    @collect_stats(Command.CREATE, _stats_registry, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        new_product = Product.from_dict(fields)

        if new_product.name in self._product_names:
            raise KeyError(f"product name '{new_product.name}' is already taken")

        product_id = self._id_generator()

        self._storage[product_id] = new_product
        self._product_names.add(new_product.name)

        return product_id

    @collect_stats(Command.READ, _stats_registry, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")
        return self._storage[product_id]

    @collect_stats(Command.UPDATE, _stats_registry, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        current_product = self._storage[product_id]
        updated_product = current_product.get_merged_data(fields)

        if (
            updated_product.name != current_product.name
            and updated_product.name in self._product_names
        ):
            raise KeyError(f"product name '{updated_product.name}' is already taken")

        if updated_product.name != current_product.name:
            self._product_names.remove(current_product.name)
            self._product_names.add(updated_product.name)

        self._storage[product_id] = updated_product
        return updated_product

    @collect_stats(Command.DELETE, _stats_registry, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        removed_product = self._storage.pop(product_id)
        self._product_names.remove(removed_product.name)
        return product_id

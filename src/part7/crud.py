from collections.abc import Callable, Iterable, Iterator
from copy import deepcopy
from typing import Any, ClassVar, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


class ProductCrud:
    _stats: ClassVar[Registry] = {}

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        self._storage: dict[int, Product] = {}
        self._product_names: set[str] = set()

        self._id_generator = (
            get_snowflake_id_generator() if id_generator is None else id_generator
        )

    def _ensure_name_available(self, name: str) -> None:
        if name in self._product_names:
            raise KeyError(f"product name '{name}' is already taken")

    def _get_product(self, product_id: int) -> Product:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        return self._storage[product_id]

    def _store_product(self, product_id: int, product: Product) -> None:
        self._storage[product_id] = product
        self._product_names.add(product.name)

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        product_crud = cls()

        for product_id, product in pairs:
            if product_id in product_crud._storage:
                raise KeyError(f"product id {product_id} is already taken")

            product_crud._ensure_name_available(product.name)
            product_crud._store_product(product_id, product)

        return product_crud

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._storage.items())

    def __len__(self) -> int:
        return len(self._storage)

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(self._stats)

    @collect_stats(Command.CREATE, _stats, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)
        self._ensure_name_available(product.name)

        product_id = self._id_generator()
        self._store_product(product_id, product)

        return product_id

    @collect_stats(Command.READ, _stats, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        return self._get_product(product_id)

    @collect_stats(Command.UPDATE, _stats, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        old_product = self._get_product(product_id)
        new_product = old_product.get_merged_data(fields)

        if new_product.name != old_product.name:
            self._ensure_name_available(new_product.name)
            self._product_names.remove(old_product.name)

        self._store_product(product_id, new_product)

        return new_product

    @collect_stats(Command.DELETE, _stats, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        product = self._get_product(product_id)

        del self._storage[product_id]
        self._product_names.remove(product.name)

        return product_id

from collections.abc import Callable, Iterable, Iterator
from typing import Any, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .models.stats import CallStat
from .snowflake import get_snowflake_id_generator


_SHARED_REGISTRY: Registry = {}


class ProductCrud:
    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        if id_generator is None:
            id_generator = get_snowflake_id_generator()
        self._id_generator = id_generator
        self._store: dict[int, Product] = {}
        self._names: set[str] = set()

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        instance = cls()
        for product_id, product in pairs:
            if product_id in instance._store:
                raise KeyError(f"product id {product_id} is already taken")
            if product.name in instance._names:
                raise KeyError(f"product name '{product.name}' is already taken")
            instance._store[product_id] = product
            instance._names.add(product.name)
        return instance

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._store.items())

    def __len__(self) -> int:
        return len(self._store)

    @property
    def command_name_to_stat(self) -> Registry:
        result: Registry = {}
        for name, stat in _SHARED_REGISTRY.items():
            result[name] = CallStat(stat.amount_fail, stat.amount_success)
        return result

    @collect_stats(Command.CREATE, _SHARED_REGISTRY, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)
        if product.name in self._names:
            raise KeyError(f"product name '{product.name}' is already taken")
        new_id = self._id_generator()
        self._store[new_id] = product
        self._names.add(product.name)
        return new_id

    @collect_stats(Command.READ, _SHARED_REGISTRY, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._store:
            raise KeyError(f"no product with id {product_id}")
        return self._store[product_id]

    @collect_stats(Command.UPDATE, _SHARED_REGISTRY, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        if product_id not in self._store:
            raise KeyError(f"no product with id {product_id}")
        old = self._store[product_id]
        merged = old.get_merged_data(fields)
        if merged.name != old.name and merged.name in self._names:
            raise KeyError(f"product name '{merged.name}' is already taken")
        self._store[product_id] = merged
        if merged.name != old.name:
            self._names.discard(old.name)
            self._names.add(merged.name)
        return merged

    @collect_stats(Command.DELETE, _SHARED_REGISTRY, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._store:
            raise KeyError(f"no product with id {product_id}")
        product = self._store.pop(product_id)
        self._names.discard(product.name)
        return product_id

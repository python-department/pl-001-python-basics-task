import copy
from collections.abc import Callable
from typing import Any, ClassVar

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


class ProductCrud:
    _stats: ClassVar[Registry] = {}

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        self._store: dict[int, Product] = {}
        self._names: set[str] = set()
        if id_generator is None:
            self._id_generator = get_snowflake_id_generator()
        else:
            self._id_generator = id_generator

    @property
    def id_to_product(self) -> dict[int, Product]:
        return copy.deepcopy(self._store)

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(self._stats)

    @collect_stats(
        Command.CREATE,
        _stats,
        (
            ValueError,
            KeyError,
        ),
    )
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)
        if product.name in self._names:
            raise KeyError(f"product name {product.name!r} is already taken")
        new_id = self._id_generator()
        self._store[new_id] = product
        self._names.add(product.name)
        return new_id

    @collect_stats(Command.READ, _stats, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._store:
            raise KeyError(f"no product with id {product_id}")
        return self._store[product_id]

    @collect_stats(
        Command.UPDATE,
        _stats,
        (
            ValueError,
            KeyError,
        ),
    )
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        if product_id not in self._store:
            raise KeyError(f"no product with id {product_id}")
        old = self._store[product_id]
        new = old.get_merged_data(fields)
        if new.name != old.name and new.name in self._names:
            raise KeyError(f"product name {new.name!r} is already taken")
        self._store[product_id] = new
        if new.name != old.name:
            self._names.discard(old.name)
            self._names.add(new.name)
        return new

    @collect_stats(Command.DELETE, _stats, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._store:
            raise KeyError(f"no product with id {product_id}")
        product = self._store.pop(product_id)
        self._names.discard(product.name)
        return product_id

"""Create/read/update/delete operations over an in-memory product store.

The module provides :class:`ProductCrud`. Every instance owns its own store --
a mapping of product id to :class:`~src.part7.models.product.Product` -- so
callers only pass in what an operation is about.

Product values are normalised and validated by the
:class:`~src.part7.models.product.Product` model. Names should also be kept
unique within a store, and checking that a name is free should take O(1)
instead of a scan over every product.

A failed operation raises an exception and leaves the store unchanged.

The four operations should be decorated with
:func:`~src.part7.decorators.collect_stats`, which counts their
successful calls and the failed ones. A failed call is one that raised
``ValueError`` or ``KeyError`` for create and update, and ``KeyError`` for
read and delete. The counters should be filed under the
:class:`~src.part7.enumerations.Command` member of the console command that
runs the operation: ``CREATE``, ``READ``, ``UPDATE`` and ``DELETE``. They should
be shared by every instance and live for the lifetime of the process.
"""

from collections.abc import Callable, Iterable, Iterator
from copy import deepcopy
from typing import Any, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


_stat_registry: Registry = {}


class ProductCrud:
    """An in-memory product store with create/read/update/delete operations.

    The call statistics of the operations are shared by every instance.
    """

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        if id_generator is None:
            id_generator = get_snowflake_id_generator()
        self._id_generator: Callable[[], int] = id_generator
        self._products: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        new_crud = cls()
        for product_id, product in pairs:
            if product_id in new_crud._products:
                raise KeyError(f"product id {product_id} is already taken")
            new_crud._check_name_available(product.name)
            new_crud._store_product(product_id, product)
        return new_crud

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._products.items())

    def __len__(self) -> int:
        return len(self._products)

    def _get_product(self, product_id: int) -> Product:
        try:
            return self._products[product_id]
        except KeyError:
            raise KeyError(f"no product with id {product_id}") from None

    def _check_name_available(self, name: str, current_id: int | None = None) -> None:
        owner_id = self._name_to_id.get(name)
        if owner_id is not None and owner_id != current_id:
            raise KeyError(f"product name {name!r} is already taken")

    def _store_product(self, product_id: int, product: Product) -> None:
        self._products[product_id] = product
        self._name_to_id[product.name] = product_id

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(_stat_registry)

    @collect_stats(Command.CREATE, _stat_registry, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        new_product = Product.from_dict(fields)

        self._check_name_available(new_product.name)

        product_id = self._id_generator()

        self._store_product(product_id, new_product)
        return product_id

    @collect_stats(Command.READ, _stat_registry, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        return self._get_product(product_id)

    @collect_stats(Command.UPDATE, _stat_registry, (KeyError, ValueError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        old_product = self._get_product(product_id)
        new_product = old_product.get_merged_data(fields)
        self._check_name_available(new_product.name, current_id=product_id)
        if new_product.name != old_product.name:
            del self._name_to_id[old_product.name]
        self._store_product(product_id, new_product)
        return new_product

    @collect_stats(Command.DELETE, _stat_registry, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        product_name = self._get_product(product_id).name
        if self._name_to_id.get(product_name) != product_id:
            raise KeyError
        del self._name_to_id[product_name]
        del self._products[product_id]
        return product_id

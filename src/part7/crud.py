"""Create/read/update/delete operations over an in-memory product store.

The module provides :class:`ProductCrud`. Every instance owns its own store --
a mapping of product id to :class:`~src.part7.models.product.Product` -- so
callers only pass in what an operation is about.

Product values are normalised and validated by the
:class:`~src.part7.models.product.Product` model. Names should also be kept
unique within a store, and checking that a name is free should take O(1)
instead of a scan over every product.

A failed operation raises an exception and leaves the store unchanged.

Iterating over a store yields its ``(product id, product)`` pairs,
:meth:`ProductCrud.from_pairs` builds a store back from such pairs, and
``len`` of a store is the number of products in it.

The four operations should be decorated with
:func:`~src.part7.decorators.collect_stats`, which counts their
successful calls and the failed ones. A failed call is one that raised
``ValueError`` or ``KeyError`` for create and update, and ``KeyError`` for
read and delete. The counters should be filed under the
:class:`~src.part7.enumerations.Command` member of the console command that
runs the operation: ``CREATE``, ``READ``, ``UPDATE`` and ``DELETE``. They should
be shared by every instance and live for the lifetime of the process.
"""

import copy
from collections.abc import Callable, Iterable, Iterator
from decimal import Decimal
from typing import Any, Self, ClassVar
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

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        store = cls()
        for product_id, product in pairs:
            if product_id in store._id_to_product:
                raise KeyError(f"product id {product_id} is already taken")
            if product.name in store._name_to_id:
                raise KeyError(f"product name '{product.name}' is already taken")
            store._id_to_product[product_id] = product
            store._name_to_id[product.name] = product_id
        return store

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._id_to_product.items())

    def __len__(self) -> int:
        return len(self._id_to_product)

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

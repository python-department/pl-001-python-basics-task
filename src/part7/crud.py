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

from collections.abc import Callable, Iterable, Iterator
from copy import deepcopy
from typing import Any, ClassVar, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


class ProductCrud:
    _command_name_to_stat: ClassVar[Registry] = {}

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        self._id_generator = (
            id_generator if id_generator is not None else get_snowflake_id_generator()
        )
        self._id_to_product: dict[int, Product] = {}
        self._names: set[str] = set()

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        products = cls()
        for product_id, product in pairs:
            if product_id in products._id_to_product:
                raise KeyError(f"product id {product_id} is already taken")
            if product.name in products._names:
                raise KeyError(f"product name '{product.name}' is already taken")
            products._id_to_product[product_id] = product
            products._names.add(product.name)
        return products

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._id_to_product.items())

    def __len__(self) -> int:
        return len(self._id_to_product)

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(self._command_name_to_stat)

    @collect_stats(
        Command.CREATE, _command_name_to_stat, exceptions_allowed=(ValueError, KeyError)
    )
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)
        if product.name in self._names:
            raise KeyError(f"product name '{product.name}' is already taken")
        product_id = self._id_generator()
        self._id_to_product[product_id] = product
        self._names.add(product.name)

        return product_id

    @collect_stats(Command.READ, _command_name_to_stat, exceptions_allowed=(KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")
        return self._id_to_product[product_id]

    @collect_stats(
        Command.UPDATE, _command_name_to_stat, exceptions_allowed=(ValueError, KeyError)
    )
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")
        new_product = self._id_to_product[product_id].get_merged_data(fields)
        if (
            new_product.name in self._names
            and new_product.name != self._id_to_product[product_id].name
        ):
            raise KeyError(f"product name '{new_product.name}' is already taken")
        self._names.discard(self._id_to_product[product_id].name)
        self._id_to_product[product_id] = new_product
        self._names.add(self._id_to_product[product_id].name)

        return self._id_to_product[product_id]

    @collect_stats(
        Command.DELETE, _command_name_to_stat, exceptions_allowed=(KeyError,)
    )
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")
        self._names.discard(self._id_to_product[product_id].name)
        del self._id_to_product[product_id]
        return product_id

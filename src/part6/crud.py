"""Create/read/update/delete operations over an in-memory product store.

The module provides :class:`ProductCrud`. Every instance owns its own store --
a mapping of product id to :class:`~src.part6.models.product.Product` -- so
callers only pass in what an operation is about.

Product values are normalised and validated by the
:class:`~src.part6.models.product.Product` model. Names should also be kept
unique within a store, and checking that a name is free should take O(1)
instead of a scan over every product.

A failed operation raises an exception and leaves the store unchanged.

The four operations should be decorated with
:func:`~src.part6.decorators.collect_stats`, which counts their
successful calls and the failed ones. A failed call is one that raised
``ValueError`` or ``KeyError`` for create and update, and ``KeyError`` for
read and delete. The counters should be filed under the
:class:`~src.part6.enumerations.Command` member of the console command that
runs the operation: ``CREATE``, ``READ``, ``UPDATE`` and ``DELETE``. They should
be shared by every instance and live for the lifetime of the process.
"""

import copy
from collections.abc import Callable
from typing import Any

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


_stat_reg: Registry = {}


class ProductCrud:
    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        if id_generator is None:
            id_generator = get_snowflake_id_generator()
        self._id_generator = id_generator
        self._products: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

    @property
    def id_to_product(self) -> dict[int, Product]:
        return copy.deepcopy(self._products)

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(_stat_reg)

    @collect_stats(Command.CREATE, _stat_reg, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:

        product = Product.from_dict(fields)

        if product.name in self._name_to_id:
            raise KeyError(f"product name '{product.name}' is already taken")

        product_id = self._id_generator()

        self._products[product_id] = product
        self._name_to_id[product.name] = product_id
        return product_id

    @collect_stats(Command.READ, _stat_reg, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._products:
            raise KeyError(f"no product with id {product_id}")
        return self._products[product_id]

    @collect_stats(Command.UPDATE, _stat_reg, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:

        if product_id not in self._products:
            raise KeyError(f"no product with id {product_id}")

        old_product = self._products[product_id]

        updated_product = old_product.get_merged_data(fields)

        if updated_product.name != old_product.name:
            if updated_product.name in self._name_to_id:
                raise KeyError(
                    f"product name '{updated_product.name}' is already taken"
                )
            del self._name_to_id[old_product.name]
            self._name_to_id[updated_product.name] = product_id

        self._products[product_id] = updated_product

        return updated_product

    @collect_stats(Command.DELETE, _stat_reg, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._products:
            raise KeyError(f"no product with id {product_id}")

        product = self._products.pop(product_id)
        del self._name_to_id[product.name]
        return product_id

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

from collections.abc import Callable
from .models.stats import CallStat
from decimal import Decimal
from typing import Any
from copy import deepcopy

from .decorators import Registry
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator
from .enumerations import Command
from .decorators import collect_stats


class ProductCrud:
    """An in-memory product store with create/read/update/delete operations.

    The call statistics of the operations are shared by every instance.
    """

    registry = {str(Command.CREATE): CallStat(), str(Command.READ): CallStat(), str(Command.UPDATE): CallStat(), str(Command.DELETE): CallStat()}
    decorators = {Command.CREATE: collect_stats(Command.CREATE, registry, (ValueError, KeyError)),\
                 Command.READ: collect_stats(Command.READ, registry, (KeyError,)), \
                 Command.UPDATE: collect_stats(Command.UPDATE, registry, (ValueError, KeyError)), \
                 Command.DELETE: collect_stats(Command.DELETE, registry, (KeyError,)), \
                 }

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        """Initialise an empty store.

        Args:
            id_generator: A zero-argument function returning the identifier
                for a new product. It is expected to return an identifier that
                the store does not use yet. When ``None``, a new generator
                from
                :func:`~src.part6.snowflake.get_snowflake_id_generator`
                with the default settings is used.
        """
        if id_generator is not None:
            self.id_generator = id_generator
        else:
            self.id_generator = get_snowflake_id_generator()

        self.storage: dict[int, Product] = {}
        self.names: set[str] = set()

    @property
    def id_to_product(self) -> dict[int, Product]:
        """A snapshot of the store, a mapping of product id to product.

        Every access builds a deep copy: neither changing the returned
        dictionary nor changing a product in it affects the store, and later
        operations on the store do not show up in an earlier snapshot. Reading
        it is not counted in the call statistics.
        """
        return deepcopy(self.storage)

    @property
    def command_name_to_stat(self) -> Registry:
        """A snapshot of the call statistics of the four operations.

        The statistics are shared by every instance, so the snapshot counts the
        calls made through all of them. Every access builds a deep copy: neither
        changing the returned dictionary nor changing a record in it affects the
        statistics, and later calls do not show up in an earlier snapshot.
        """
        return deepcopy(self.registry)
    
    @decorators[Command.CREATE]
    def create_product(self, fields: dict[str, Any]) -> int:
        """Add a new product to the store and return its identifier.

        Args:
            fields: A dictionary with the ``name``, ``price`` and ``quantity``
                keys describing the product, as accepted by
                :meth:`~src.part6.models.product.Product.from_dict`. The
                dictionary is not modified.

        Returns:
            The identifier issued by the id generator for the new product.

        Raises:
            KeyError: If one of the three keys is missing from ``fields``, or a
                product with the same normalised name already exists.
            ValueError: If the product model rejects a value, or the id
                generator raises it.
        """
        product = Product.from_dict(fields)
        if product.name in self.names:
            raise KeyError(f"product name '{product.name}' is already taken")
        id = self.id_generator()
        self.names.add(product.name)
        self.storage[id] = product

        return id
    
    @decorators[Command.READ]
    def read_product(self, product_id: int) -> Product:
        """Return the product stored under ``product_id``.

        Args:
            product_id: The identifier to look up.

        Returns:
            The stored product itself, not a copy. :meth:`update_product`
            replaces it with a new object, so a product read earlier keeps the
            old values.

        Raises:
            KeyError: If no product has that identifier.
        """
        if product_id not in self.storage:
            raise KeyError(f"no product with id {product_id}")
        return self.storage[product_id]
    
    @decorators[Command.UPDATE]
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        """Change the fields of the product stored under ``product_id``.

        ``fields`` may carry any subset of ``name``, ``price`` and
        ``quantity``; a key that is missing keeps the value the product
        already has. Renaming a product to its own current name is allowed.

        Args:
            product_id: The identifier of the product to change.
            fields: A dictionary with the new values, as accepted by
                :meth:`~src.part6.models.product.Product.get_merged_data`.
                The dictionary is not modified.

        Returns:
            The new product now stored under ``product_id``. It replaces the
            previous object, which is not changed.

        Raises:
            KeyError: If no product has that identifier, or the new normalised
                name is taken by another product.
            ValueError: If the product model rejects a new value.

        When either is raised, the product is left unchanged, including the
        fields whose new values are valid.
        """
        if product_id not in self.storage:
            raise KeyError(f"no product with id {product_id}")

        if not (new_name := fields.get("name")):
            new_name = self.storage[product_id].name

        if not (new_price := fields.get("price")):
            new_price = self.storage[product_id].price

        if not (new_quantity := fields.get("quantity")):
             new_quantity = self.storage[product_id].quantity

        if new_name in self.names and new_name != self.storage[product_id].name:
            raise KeyError(f"product name '{new_name}' is already taken")

        self.names.remove(self.storage[product_id].name)
        self.names.add(new_name)
        self.storage[product_id] = Product(new_name, new_price, new_quantity)
        return self.storage[product_id]

        

    @decorators[Command.DELETE]
    def delete_product(self, product_id: int) -> int:
        """Remove the product stored under ``product_id``.

        Args:
            product_id: The identifier of the product to remove.

        Returns:
            ``product_id``.

        Raises:
            KeyError: If no product has that identifier.
        """
        if product_id not in self.storage:
            raise KeyError(f"no product with id {product_id}")

        self.names.remove(self.storage[product_id].name)
        del self.storage[product_id]
        return product_id
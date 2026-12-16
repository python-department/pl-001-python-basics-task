"""Create/read/update/delete operations over an in-memory product store.

The module provides :class:`ProductCrud`. Every instance owns its own store --
a mapping of product id to :class:`~src.part6.models.product.Product` -- so
callers only pass in what an operation is about.

Product values are normalised and validated by the
:class:`~src.part6.models.product.Product` model. Names are kept unique within
a store through a separate name index, so checking that a name is free takes
O(1) instead of a scan over every product.

A failed operation raises an exception and leaves the store unchanged.

The four operations are decorated with
:func:`~src.part6.decorators.collect_stats`, which counts their successful
calls and the failed ones. A failed call is one that raised ``ValueError`` or
``KeyError`` for create and update, and ``KeyError`` for read and delete. The
counters are filed under the :class:`~src.part6.enumerations.Command` member of
the console command that runs the operation: ``CREATE``, ``READ``, ``UPDATE``
and ``DELETE``. They are shared by every instance and live for the lifetime of
the process.
"""

from collections.abc import Callable
from copy import deepcopy
from typing import Any, ClassVar

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


class ProductCrud:
    """An in-memory product store with create/read/update/delete operations.

    The call statistics of the operations are shared by every instance.
    """

    # Statistics of the four operations, shared by every store in the process.
    _stats_registry: ClassVar[Registry] = {}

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
        if id_generator is None:
            id_generator = get_snowflake_id_generator()

        self._id_generator: Callable[[], int] = id_generator
        self._id_to_product: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

    @property
    def id_to_product(self) -> dict[int, Product]:
        """A snapshot of the store, a mapping of product id to product.

        Every access builds a deep copy: neither changing the returned
        dictionary nor changing a product in it affects the store, and later
        operations on the store do not show up in an earlier snapshot. Reading
        it is not counted in the call statistics.
        """
        return deepcopy(self._id_to_product)

    @property
    def command_name_to_stat(self) -> Registry:
        """A snapshot of the call statistics of the four operations.

        The statistics are shared by every instance, so the snapshot counts the
        calls made through all of them. Every access builds a deep copy: neither
        changing the returned dictionary nor changing a record in it affects the
        statistics, and later calls do not show up in an earlier snapshot.
        """
        return deepcopy(self._stats_registry)

    @collect_stats(Command.CREATE, _stats_registry, (ValueError, KeyError))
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

        if product.name in self._name_to_id:
            raise KeyError(f"product name '{product.name}' is already taken")

        product_id = self._id_generator()
        self._id_to_product[product_id] = product
        self._name_to_id[product.name] = product_id
        return product_id

    @collect_stats(Command.READ, _stats_registry, (KeyError,))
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
        product = self._id_to_product.get(product_id)
        if product is None:
            raise KeyError(f"no product with id {product_id}")
        return product

    @collect_stats(Command.UPDATE, _stats_registry, (ValueError, KeyError))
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
        product = self._id_to_product.get(product_id)
        if product is None:
            raise KeyError(f"no product with id {product_id}")

        new_product = product.get_merged_data(fields)

        if new_product.name != product.name and new_product.name in self._name_to_id:
            raise KeyError(f"product name '{new_product.name}' is already taken")

        if new_product.name != product.name:
            del self._name_to_id[product.name]
            self._name_to_id[new_product.name] = product_id

        self._id_to_product[product_id] = new_product
        return new_product

    @collect_stats(Command.DELETE, _stats_registry, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        """Remove the product stored under ``product_id``.

        Args:
            product_id: The identifier of the product to remove.

        Returns:
            ``product_id``.

        Raises:
            KeyError: If no product has that identifier.
        """
        product = self._id_to_product.get(product_id)
        if product is None:
            raise KeyError(f"no product with id {product_id}")

        del self._id_to_product[product_id]
        del self._name_to_id[product.name]
        return product_id

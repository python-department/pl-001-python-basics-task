import copy
from collections.abc import Callable, Iterable, Iterator
from typing import Any, ClassVar, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


class ProductCrud:
    """An in-memory product store with create/read/update/delete operations.

    The call statistics of the operations are shared by every instance.
    """

    _stats: ClassVar[Registry] = {}

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        if id_generator is None:
            self._id_generator = get_snowflake_id_generator()
        else:
            self._id_generator = id_generator

        self._storage: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._storage.items())

    def __len__(self) -> int:
        return len(self._storage)

    def _check_product_id_in_storage(self, product_id: int) -> None:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(self._stats)

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        crud = cls()
        for product_id, product in pairs:
            if product_id in crud._storage:
                raise KeyError(f"product id {product_id} is already taken")
            if product.name in crud._name_to_id:
                raise KeyError(f"product name '{product.name}' is already taken")
            crud._storage[product_id] = product
            crud._name_to_id[product.name] = product_id
        return crud

    @collect_stats(Command.CREATE, _stats, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)

        if product.name in self._name_to_id:
            raise KeyError(f"product name '{product.name}' is already taken")

        new_id = self._id_generator()

        self._storage[new_id] = product
        self._name_to_id[product.name] = new_id
        return new_id

    @collect_stats(Command.READ, _stats, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        self._check_product_id_in_storage(product_id)
        return self._storage[product_id]

    @collect_stats(Command.UPDATE, _stats, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        self._check_product_id_in_storage(product_id)

        old_product = self._storage[product_id]
        updated_product = old_product.get_merged_data(fields)

        existing_id = self._name_to_id.get(updated_product.name)
        if (existing_id is not None) and (existing_id != product_id):
            raise KeyError(f"product name '{updated_product.name}' is already taken")

        new_name = updated_product.name
        old_name = old_product.name

        if new_name != old_name:
            del self._name_to_id[old_name]
            self._name_to_id[new_name] = product_id

        self._storage[product_id] = updated_product

        return updated_product

    @collect_stats(Command.DELETE, _stats, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        self._check_product_id_in_storage(product_id)

        deletable = self._storage.pop(product_id)
        del self._name_to_id[deletable.name]

        return product_id

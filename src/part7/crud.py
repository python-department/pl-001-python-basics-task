import copy
from collections.abc import Callable, Iterable, Iterator
from typing import Any, ClassVar, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


class ProductCrud:
    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        if id_generator is None:
            id_generator = get_snowflake_id_generator()
        self._id_generator = id_generator
        self._storage: dict[int, Product] = {}
        self._product_names: dict[str, int] = {}

    _command_stats: ClassVar[Registry] = {}

    def _get_product(self, product_id: int) -> Product:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")
        return self._storage[product_id]

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        instance = cls()
        for ind, prod in pairs:
            if ind in instance._storage:
                raise KeyError(f"product id {ind} is already taken")
            if prod.name in instance._product_names:
                raise KeyError(f"product name '{prod.name}' is already taken")
            instance._storage[ind] = prod
            instance._product_names[prod.name] = ind
        return instance

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._storage.items())

    def __len__(self) -> int:
        return len(self._storage)

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(self._command_stats)

    @collect_stats(Command.CREATE, _command_stats, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:

        product = Product.from_dict(fields)
        if product.name in self._product_names:
            raise KeyError(f"product name '{product.name}' is already taken")

        product_id = self._id_generator()

        self._storage[product_id] = product
        self._product_names[product.name] = product_id

        return product_id

    @collect_stats(Command.READ, _command_stats, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        return self._get_product(product_id)

    @collect_stats(Command.UPDATE, _command_stats, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:

        old_product = self._get_product(product_id)

        new_product = old_product.get_merged_data(fields)

        if (
            new_product.name in self._product_names
            and new_product.name != old_product.name
        ):
            raise KeyError(f"product name '{new_product.name}' is already taken")

        if old_product.name != new_product.name:
            del self._product_names[old_product.name]
            self._product_names[new_product.name] = product_id

        self._storage[product_id] = new_product
        return new_product

    @collect_stats(Command.DELETE, _command_stats, (KeyError,))
    def delete_product(self, product_id: int) -> int:

        product = self._get_product(product_id)
        self._storage.pop(product_id)

        del self._product_names[product.name]
        return product_id

import copy
from collections.abc import Callable, Iterable, Iterator
from typing import Any, Final

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


STATS_REGISTRY: Final[Registry] = {}


class ProductCrud:
    def __init__(
        self,
        id_generator: Callable[[], int] | None = None,
    ) -> None:
        if id_generator is None:
            id_generator = get_snowflake_id_generator()
        self._id_generator = id_generator
        self._id_to_product: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._id_to_product.items())

    def __len__(self) -> int:
        return len(self._id_to_product)

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> "ProductCrud":
        crud = cls()
        for product_id, product in pairs:
            if product_id in crud._id_to_product:
                raise KeyError(f"product id {product_id} is already taken")
            if product.name in crud._name_to_id:
                raise KeyError(f"product name '{product.name}' is already taken")
            crud._id_to_product[product_id] = product
            crud._name_to_id[product.name] = product_id
        return crud

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(STATS_REGISTRY)

    @collect_stats(Command.CREATE, STATS_REGISTRY, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)
        if product.name in self._name_to_id:
            raise KeyError(f"product name '{product.name}' is already taken")

        new_id = self._id_generator()
        self._id_to_product[new_id] = product
        self._name_to_id[product.name] = new_id
        return new_id

    @collect_stats(Command.READ, STATS_REGISTRY, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")
        return self._id_to_product[product_id]

    @collect_stats(Command.UPDATE, STATS_REGISTRY, (ValueError, KeyError))
    def update_product(
        self,
        product_id: int,
        fields: dict[str, Any],
    ) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        current = self._id_to_product[product_id]
        new_product = current.get_merged_data(fields)

        if new_product.name != current.name and new_product.name in self._name_to_id:
            raise KeyError(f"product name '{new_product.name}' is already taken")

        if new_product.name != current.name:
            del self._name_to_id[current.name]
            self._name_to_id[new_product.name] = product_id

        self._id_to_product[product_id] = new_product
        return new_product

    @collect_stats(Command.DELETE, STATS_REGISTRY, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")
        product = self._id_to_product.pop(product_id)
        del self._name_to_id[product.name]
        return product_id

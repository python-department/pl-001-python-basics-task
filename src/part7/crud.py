from collections.abc import Callable, Iterable, Iterator
from copy import deepcopy
from typing import Any, ClassVar, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


exceptions_allowed_1: tuple[type[Exception], ...] = (ValueError, KeyError)
exceptions_allowed_2: tuple[type[Exception], ...] = (KeyError,)


def check_repeated_names(
    name: str,
    name_to_id: dict[str, int],
    current_id: int | None = None,
) -> None:
    existing_id = name_to_id.get(name)

    if existing_id is not None and existing_id != current_id:
        raise KeyError(f"product name '{name}' is already taken")


class ProductCrud:
    _stats: ClassVar[Registry] = {}

    def __init__(
        self,
        id_generator: Callable[[], int] | None = None,
    ) -> None:
        self._id_generator = (
            get_snowflake_id_generator() if id_generator is None else id_generator
        )

        self._storage: dict[int, Product] = {}
        self._name_to_id: dict[str, int] = {}

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        product_crud = cls()

        for id, product in pairs:
            if id in product_crud._storage:
                raise KeyError(f"product id {id} is already taken")

            check_repeated_names(product.name, product_crud._name_to_id)

            product_crud._storage[id] = product
            product_crud._name_to_id[product.name] = id

        return product_crud

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        for id in self._storage:
            pair = (id, self._storage[id])
            yield pair

    def __len__(self) -> int:
        return len(self._storage)

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(self._stats)

    @collect_stats(Command.CREATE, _stats, exceptions_allowed_1)
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)

        check_repeated_names(product.name, self._name_to_id)

        product_id = self._id_generator()

        self._storage[product_id] = product
        self._name_to_id[product.name] = product_id

        return product_id

    @collect_stats(Command.READ, _stats, exceptions_allowed_2)
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        return self._storage[product_id]

    @collect_stats(Command.UPDATE, _stats, exceptions_allowed_1)
    def update_product(
        self,
        product_id: int,
        fields: dict[str, Any],
    ) -> Product:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        old_product = self._storage[product_id]
        new_product = old_product.get_merged_data(fields)

        check_repeated_names(
            new_product.name,
            self._name_to_id,
            product_id,
        )

        del self._name_to_id[old_product.name]

        self._storage[product_id] = new_product
        self._name_to_id[new_product.name] = product_id

        return new_product

    @collect_stats(Command.DELETE, _stats, exceptions_allowed_2)
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        product = self._storage.pop(product_id)
        del self._name_to_id[product.name]

        return product_id

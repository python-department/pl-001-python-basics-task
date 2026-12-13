from collections.abc import Callable, Iterable, Iterator
from copy import deepcopy
from typing import Any, ClassVar, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake.snowflake_id import get_snowflake_id_generator


CREATE_EXCEPTIONS: tuple[type[Exception], ...] = (ValueError, KeyError)
READ_EXCEPTIONS: tuple[type[Exception], ...] = (KeyError,)
UPDATE_EXCEPTIONS: tuple[type[Exception], ...] = (ValueError, KeyError)
DELETE_EXCEPTIONS: tuple[type[Exception], ...] = (KeyError,)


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

        for product_id, product in pairs:
            if product_id in product_crud._storage:
                raise KeyError(f"product id {product_id} is already taken")

            check_repeated_names(product.name, product_crud._name_to_id)

            product_crud._storage[product_id] = product
            product_crud._name_to_id[product.name] = product_id

        return product_crud

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        for product_id in self._storage:
            yield product_id, self._storage[product_id]

    def __len__(self) -> int:
        return len(self._storage)

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(self._stats)

    def _get_product(self, product_id: int) -> Product:
        if product_id not in self._storage:
            raise KeyError(f"no product with id {product_id}")

        return self._storage[product_id]

    @collect_stats(Command.CREATE, _stats, CREATE_EXCEPTIONS)
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)

        check_repeated_names(product.name, self._name_to_id)

        product_id = self._id_generator()

        self._storage[product_id] = product
        self._name_to_id[product.name] = product_id

        return product_id

    @collect_stats(Command.READ, _stats, READ_EXCEPTIONS)
    def read_product(self, product_id: int) -> Product:
        return self._get_product(product_id)

    @collect_stats(Command.UPDATE, _stats, UPDATE_EXCEPTIONS)
    def update_product(
        self,
        product_id: int,
        fields: dict[str, Any],
    ) -> Product:
        old_product = self._get_product(product_id)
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

    @collect_stats(Command.DELETE, _stats, DELETE_EXCEPTIONS)
    def delete_product(self, product_id: int) -> int:
        product = self._get_product(product_id)

        self._storage.pop(product_id)
        del self._name_to_id[product.name]

        return product_id

from copy import deepcopy
from typing import Any, Callable, Iterable, Iterator

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator

_STATS_REGISTRY: Registry = {}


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

    @property
    def command_name_to_stat(self) -> Registry:
        return deepcopy(_STATS_REGISTRY)

    @classmethod
    def from_pairs(
        cls,
        pairs: Iterable[tuple[int, Product]],
    ) -> "ProductCrud":
        instance = cls()

        for product_id, product in pairs:
            if product_id in instance._id_to_product:
                raise KeyError(
                    f"product id {product_id} is already taken"
                )
            if product.name in instance._name_to_id:
                raise KeyError(
                    f"product name '{product.name}' is already taken"
                )

            instance._id_to_product[product_id] = product
            instance._name_to_id[product.name] = product_id

        return instance

    @collect_stats(
        Command.CREATE,
        _STATS_REGISTRY,
        (ValueError, KeyError),
    )
    def create_product(self, fields: dict[str, Any]) -> int:
        product = Product.from_dict(fields)

        if product.name in self._name_to_id:
            raise KeyError(
                f"product name '{product.name}' is already taken"
            )

        product_id = self._id_generator()

        self._id_to_product[product_id] = product
        self._name_to_id[product.name] = product_id
        return product_id

    @collect_stats(
        Command.READ,
        _STATS_REGISTRY,
        (KeyError,),
    )
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")
        return self._id_to_product[product_id]

    @collect_stats(
        Command.UPDATE,
        _STATS_REGISTRY,
        (ValueError, KeyError),
    )
    def update_product(
        self,
        product_id: int,
        fields: dict[str, Any],
    ) -> Product:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        current = self._id_to_product[product_id]
        merged = current.get_merged_data(fields)

        if (
            merged.name != current.name
            and merged.name in self._name_to_id
        ):
            raise KeyError(
                f"product name '{merged.name}' is already taken"
            )

        self._id_to_product[product_id] = merged

        if merged.name != current.name:
            del self._name_to_id[current.name]
            self._name_to_id[merged.name] = product_id

        return merged

    @collect_stats(
        Command.DELETE,
        _STATS_REGISTRY,
        (KeyError,),
    )
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._id_to_product:
            raise KeyError(f"no product with id {product_id}")

        product = self._id_to_product[product_id]
        del self._name_to_id[product.name]
        del self._id_to_product[product_id]
        return product_id
import copy
from collections.abc import Callable, Iterable, Iterator
from typing import Any, ClassVar, Self

from .decorators import Registry, collect_stats
from .enumerations import Command
from .models.product import Product
from .snowflake import get_snowflake_id_generator


class ProductCrud:
    _stats: ClassVar[Registry] = {}

    def __init__(self, id_generator: Callable[[], int] | None = None) -> None:
        self._s: dict[int, Product] = {}
        self._n: set[str] = set()
        if id_generator is None:
            self._id_generator = get_snowflake_id_generator()
        else:
            self._id_generator = id_generator

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, Product]]) -> Self:
        s = cls()
        for product_id, p in pairs:
            if product_id in s._s:
                raise KeyError(f"product id {product_id} is already taken")
            if p.name in s._n:
                raise KeyError(f"product name {p.name!r} is already taken")
            s._s[product_id] = p
            s._n.add(p.name)
        return s

    def __iter__(self) -> Iterator[tuple[int, Product]]:
        return iter(self._s.items())

    def __len__(self) -> int:
        return len(self._s)

    @property
    def command_name_to_stat(self) -> Registry:
        return copy.deepcopy(self._stats)

    @collect_stats(Command.CREATE, _stats, (ValueError, KeyError))
    def create_product(self, fields: dict[str, Any]) -> int:
        p = Product.from_dict(fields)
        if p.name in self._n:
            raise KeyError(f"product name {p.name!r} is already taken")
        new_id = self._id_generator()
        self._s[new_id] = p
        self._n.add(p.name)
        return new_id

    @collect_stats(Command.READ, _stats, (KeyError,))
    def read_product(self, product_id: int) -> Product:
        if product_id not in self._s:
            raise KeyError(f"no product with id {product_id}")
        return self._s[product_id]

    @collect_stats(Command.UPDATE, _stats, (ValueError, KeyError))
    def update_product(self, product_id: int, fields: dict[str, Any]) -> Product:
        if product_id not in self._s:
            raise KeyError(f"no product with id {product_id}")
        old = self._s[product_id]
        new = old.get_merged_data(fields)
        if new.name != old.name and new.name in self._n:
            raise KeyError(f"product name {new.name!r} is already taken")
        self._s[product_id] = new
        if new.name != old.name:
            self._n.discard(old.name)
            self._n.add(new.name)
        return new

    @collect_stats(Command.DELETE, _stats, (KeyError,))
    def delete_product(self, product_id: int) -> int:
        if product_id not in self._s:
            raise KeyError(f"no product with id {product_id}")
        p = self._s.pop(product_id)
        self._n.discard(p.name)
        return product_id

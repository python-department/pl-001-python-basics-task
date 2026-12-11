"""Persistence of a product store in a JSON file.

The module provides :class:`FileStorage`. The file holds a single JSON object
that maps every product id to an object with the fields of the product: the
``name`` string, the ``price`` string holding a decimal number with two
fractional digits and the ``quantity`` integer::

    {
        "1": {"name": "cordless drill", "price": "89.90", "quantity": 12}
    }

JSON object keys are always strings, so the ids are written as strings and
converted back to ``int`` on loading.
"""

from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path
from .models.product import Product
from json import dumps, loads



class FileStorage:
    """Saves products to a JSON file and loads them back."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        try:
            file = self._path.read_text(encoding="utf-8")
            
        except FileNotFoundError:
            return
        
        if not file.strip():
            return
        data = loads(file)
        for product_id, product in data.items():
            yield (int(product_id), Product.from_dict(product, json=True))
                        
    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data = {}

        for product_id, product in pairs:
            prod_dict = product.to_dict(json=True)
            data[str(product_id)] = prod_dict

        text = dumps(data, indent=4)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(text, encoding="utf-8")

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

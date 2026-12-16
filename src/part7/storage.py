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

import json
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path

from .constants import FILE_ENCODING, JSON_INDENT
from .models.product import Product


class FileStorage:
    """Saves products to a JSON file and loads them back."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        try:
            file = self._path.read_text(encoding=FILE_ENCODING)
        except FileNotFoundError:
            return

        if not file.strip():
            return

        for product_id_str, fields in json.loads(file).items():
            product_id = int(product_id_str)
            product = Product.from_dict(fields, json=True)
            yield product_id, product

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data: dict[str, dict[str, object]] = {}

        for product_id, product in pairs:
            data[str(product_id)] = product.to_dict(json=True)

        file = json.dumps(data, indent=JSON_INDENT)

        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(file, encoding=FILE_ENCODING)

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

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

from .models.product import Product


class FileStorage:
    """Saves products to a JSON file and loads them back."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        if not self._path.exists():
            return
        with self._path.open("r", encoding="utf-8") as file:
            text = file.read()
            if not text.strip():
                return
        loaded_data = json.loads(text)
        for loaded_id, loaded_fields in loaded_data.items():
            yield (int(loaded_id), Product.from_dict(loaded_fields, json=True))

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data = {}
        for product_id, product in pairs:
            data[str(product_id)] = product.to_dict(json=True)
        json_text = json.dumps(data, indent=4)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("w", encoding="utf-8") as file:
            file.write(json_text)

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

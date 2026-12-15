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
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        if not self.path.exists():
            return

        content = self.path.read_text(encoding="utf-8")

        if not content.strip():
            return

        data = json.loads(content)

        for product_id, fields in data.items():
            product = Product.from_dict(fields, json=True)
            yield int(product_id), product

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data = {}

        for product_id, product in pairs:
            data[str(product_id)] = product.to_dict(json=True)

        content = json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
        )

        self.path.parent.mkdir(parents=True, exist_ok=True)

        temp_path = self.path.with_name(self.path.name + ".tmp")

        try:
            temp_path.write_text(content, encoding="utf-8")
            temp_path.replace(self.path)
        finally:
            if temp_path.exists():
                temp_path.unlink()

    @contextmanager
    def autosave(
        self,
        pairs: Iterable[tuple[int, Product]],
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

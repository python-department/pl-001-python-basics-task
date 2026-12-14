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
from tempfile import TemporaryDirectory
from typing import Final

from .models.product import Product


JSON_INDENT: Final[int] = 4


class FileStorage:
    """Saves products to a JSON file and loads them back."""

    def __init__(self, path: Path | str) -> None:
        self._file_path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        try:
            content = self._file_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return

        if not content.strip():
            return

        data = json.loads(content)

        for key, fields in data.items():
            product_id = int(key)
            yield product_id, Product.from_dict(fields, json=True)

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data = {
            str(product_id): product.to_dict(json=True) for product_id, product in pairs
        }
        content = json.dumps(data, indent=JSON_INDENT, ensure_ascii=False).encode(
            "utf-8"
        )
        parent = self._file_path.parent
        parent.mkdir(parents=True, exist_ok=True)

        with TemporaryDirectory(dir=parent) as temporary_directory:
            temporary_path = Path(temporary_directory) / self._file_path.name
            temporary_path.write_bytes(content)
            temporary_path.replace(self._file_path)

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

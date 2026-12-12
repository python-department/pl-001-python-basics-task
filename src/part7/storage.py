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
from typing import Any, Final

from .models.product import Product


JSON_INDENT: Final[int] = 4
FILE_ENCODING: Final[str] = "utf-8"


class FileStorage:
    """Saves products to a JSON file and loads them back."""

    def __init__(self, path: Path | str) -> None:
        """Initialise the storage.

        The file is neither read nor created here.

        Args:
            path: The path to the JSON file that keeps the data.
        """
        self._path: Path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        """Generate the products kept in the file and their identifiers.

        The file is read when the first pair is requested, and the products are
        then built one at a time. A file that does not exist, is empty or holds
        nothing but whitespace gives no pairs.

        Yields:
            The ``(product id, product)`` pairs in the order the file lists
            them.

        Raises:
            OSError: If an existing file cannot be read.
            json.JSONDecodeError: If the file is not blank and does not hold
                valid JSON.
            KeyError: If a product lacks one of its fields.
            ValueError: If an id is not an integer, or the product model rejects
                a value.
            decimal.InvalidOperation: If a price string is not a number.
        """
        try:
            content = self._path.read_text(encoding=FILE_ENCODING)
        except FileNotFoundError:
            return
        if not content.strip():
            return
        raw_data = json.loads(content)
        if not isinstance(raw_data, dict):
            raise TypeError("Storage file must contain a JSON object")
        for raw_id, raw_product in raw_data.items():
            if not isinstance(raw_product, dict):
                raise TypeError("Product entry must be a JSON object")
            product_id = int(raw_id)
            product = Product.from_dict(raw_product, json=True)
            yield product_id, product

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        """Replace the contents of the file with the given products.

        The file and its missing parent directories are created if they do not
        exist. All pairs are consumed before anything is created or written, so
        an error raised while iterating leaves the file system as it was.

        Args:
            pairs: The ``(product id, product)`` pairs to keep. When an id is
                repeated, its last product is kept.

        Raises:
            OSError: If a directory cannot be created or the file cannot be
                written.
        """
        serialized: dict[str, dict[str, Any]] = {}
        for product_id, product in pairs:
            serialized[str(product_id)] = product.to_dict(json=True)
        content = json.dumps(serialized, indent=JSON_INDENT, ensure_ascii=False)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(content, encoding=FILE_ENCODING)

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        """Save the products when a ``with`` block is left.

        ``pairs`` is iterated only on leaving the block, so an object that
        yields its current contents on every iteration, such as
        :class:`~src.part7.crud.ProductCrud`, is saved with the changes
        made inside the block. A one-shot iterator must not be consumed inside
        the block, because only what is left of it gets saved.

        The products are saved even if the block raises; the exception then
        propagates to the caller.

        Args:
            pairs: The ``(product id, product)`` pairs to save with
                :meth:`save`.

        Yields:
            Nothing.

        Raises:
            OSError: If the file cannot be written.
        """
        try:
            yield
        finally:
            self.save(pairs)

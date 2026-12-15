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


# Encoding of the JSON file.
FILE_ENCODING: Final[str] = "utf-8"

# Number of spaces in one indentation level of the JSON file.
JSON_INDENT: Final[int] = 4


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
            text = self._path.read_text(encoding=FILE_ENCODING)
        except FileNotFoundError:
            return

        if not text.strip():
            return

        data = json.loads(text)

        for raw_id, fields in data.items():
            yield int(raw_id), Product.from_dict(fields, json=True)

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
        id_to_fields: dict[int, dict[str, Any]] = {}

        for product_id, product in pairs:
            id_to_fields[product_id] = product.to_dict(json=True)

        content = json.dumps(id_to_fields, indent=JSON_INDENT)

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

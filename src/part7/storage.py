"""JSON-file persistence for the product store."""

import json
import os
import tempfile
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Final

from .models.product import Product


JSON_INDENT: Final[int] = 4
JSON_ENSURE_ASCII: Final[bool] = False


class FileStorage:
    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        if not self._path.exists():
            return

        raw = self._path.read_text(encoding="utf-8")
        if not raw.strip():
            return

        data: dict[str, Any] = json.loads(raw)
        for key, fields in data.items():
            product_id = int(key)
            product = Product.from_dict(fields, json=True)
            yield product_id, product

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data = {
            str(product_id): product.to_dict(json=True) for product_id, product in pairs
        }
        serialized = json.dumps(
            data,
            indent=JSON_INDENT,
            ensure_ascii=JSON_ENSURE_ASCII,
        )

        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=self._path.parent,
            prefix=self._path.name,
            suffix=".tmp",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                tmp_file.write(serialized)
            os.replace(tmp_name, self._path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

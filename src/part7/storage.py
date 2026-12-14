"""Persistence of a product store in a JSON file."""

import json
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .models.product import Product


class FileStorage:
    """Saves products to a JSON file and loads them back."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        if not self._path.exists():
            return

        content = self._path.read_text(encoding="utf-8")
        if not content.strip():
            return

        raw_data: dict[str, dict[str, Any]] = json.loads(content)
        for raw_id, raw_fields in raw_data.items():
            product_id = int(raw_id)
            product = Product.from_dict(raw_fields, json=True)
            yield product_id, product

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        payload: dict[str, dict[str, Any]] = {}
        for product_id, product in pairs:
            payload[str(product_id)] = product.to_dict(json=True)

        serialized = json.dumps(payload, indent=4, ensure_ascii=False)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(serialized, encoding="utf-8")

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

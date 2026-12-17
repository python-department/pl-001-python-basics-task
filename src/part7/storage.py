import json
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .models.product import Product


class FileStorage:
    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        if not self._path.exists():
            return

        content = self._path.read_text(encoding="utf-8")
        if not content.strip():
            return

        data = json.loads(content)
        if not isinstance(data, dict):
            raise TypeError("JSON root must be an object")

        for raw_id, raw_fields in data.items():
            product_id = int(raw_id)
            if not isinstance(raw_fields, dict):
                raise TypeError(f"Invalid product data for id {raw_id}")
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
            yield None
        finally:
            self.save(pairs)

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
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return

        if not text.strip():
            return

        data: dict[str, Any] = json.loads(text)
        for raw_id, fields in data.items():
            yield int(raw_id), Product.from_dict(fields, json=True)

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data: dict[str, dict[str, Any]] = {}

        for product_id, product in pairs:
            data[str(product_id)] = product.to_dict(json=True)

        text = json.dumps(data, indent=4, ensure_ascii=False)

        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(text, encoding="utf-8")

    @contextmanager
    def autosave(self, pairs: Iterable[tuple[int, Product]]) -> Generator[None]:
        try:
            yield
        finally:
            self.save(pairs)

import json
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path

from .models.product import Product


class FileStorage:
    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        if not text.strip():
            return

        data = json.loads(text)
        for product_id_str, fields in data.items():
            product_id = int(product_id_str)
            yield product_id, Product.from_dict(fields, json=True)

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        payload = {}
        for product_id, product in pairs:
            payload[str(product_id)] = product.to_dict(json=True)

        text = json.dumps(payload, indent=4)

        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(text, encoding="utf-8")

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield None
        finally:
            self.save(pairs)

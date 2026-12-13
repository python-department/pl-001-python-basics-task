
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from json import dumps, loads
from pathlib import Path

from .models.product import Product


JSON_INDENT = 4


class FileStorage:
    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        try:
            with self._path.open(encoding="utf-8") as file:
                content = file.read()
        except FileNotFoundError:
            return

        if not content.strip():
            return

        data = loads(content)

        for raw_id, fields in data.items():
            product_id = int(raw_id)
            product = Product.from_dict(fields, json=True)
            yield product_id, product

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data = {
            str(product_id): product.to_dict(json=True)
            for product_id, product in pairs
        }

        content = dumps(data, indent=JSON_INDENT)

        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(content, encoding="utf-8")

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

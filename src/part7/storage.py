import json
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path

from .models.product import Product


class FileStorage:
    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        if not self._path.exists():
            return

        content = self._path.read_text()
        if not content.strip():
            return

        raw_data = json.loads(content)
        for raw_id, product_fields in raw_data.items():
            product_id = int(raw_id)
            product = Product.from_dict(product_fields, json=True)
            yield (product_id, product)

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data_to_save = {}
        for product_id, product in pairs:
            data_to_save[str(product_id)] = product.to_dict(json=True)

        changed = json.dumps(data_to_save, indent=4)

        self._path.parent.mkdir(exist_ok=True)
        self._path.write_text(changed)

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

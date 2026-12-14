import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Iterable

from .models.product import Product


class FileStorage:
    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        def generator() -> Generator[tuple[int, Product], None, None]:
            try:
                text = self._path.read_text(encoding="utf-8")
            except FileNotFoundError:
                return

            if not text.strip():
                return

            data = json.loads(text)

            for key, fields in data.items():
                product_id = int(key)
                product = Product.from_dict(fields, json=True)
                yield product_id, product

        return generator()

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data: dict[str, dict] = {}
        for product_id, product in pairs:
            data[str(product_id)] = product.to_dict(json=True)

        text = json.dumps(data, indent=4, ensure_ascii=False)

        parent = self._path.parent
        parent.mkdir(parents=True, exist_ok=True)

        fd, tmp_path = tempfile.mkstemp(dir=parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.replace(tmp_path, self._path)
        except BaseException:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    @contextmanager
    def autosave(self, pairs: Iterable[tuple[int, Product]]):
        try:
            yield None
        finally:
            self.save(pairs)
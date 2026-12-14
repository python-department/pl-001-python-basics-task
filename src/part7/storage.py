import json
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Final

from .models.product import Product


JSON_INDENT: Final[int] = 4
ENCODING: Final[str] = "utf-8"


class FileStorage:
    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def load(self) -> Generator[tuple[int, Product], None, None]:
        try:
            content = self._path.read_text(encoding=ENCODING)
        except FileNotFoundError:
            return

        if not content.strip():
            return

        for product_id, fields in json.loads(content).items():
            yield int(product_id), Product.from_dict(fields, json=True)

    def _write_atomically(self, content: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None

        try:
            with NamedTemporaryFile(
                mode="w",
                encoding=ENCODING,
                dir=self._path.parent,
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                temporary_file.write(content)

            temporary_path.replace(self._path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        data = {
            str(product_id): product.to_dict(json=True) for product_id, product in pairs
        }

        content = json.dumps(data, indent=JSON_INDENT)
        self._write_atomically(content)

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

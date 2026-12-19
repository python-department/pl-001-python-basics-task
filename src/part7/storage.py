"""Persistence of a product store in a JSON file."""

import json
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path

from .models.product import Product


def _describe_path(path: Path, *, verbose: bool = False) -> str:
    text = str(path)
    if text.endswith(("/", "\\")):
        text = text[:-1]
    if not text:
        return "."
    if text.startswith("~"):
        prefix_mark = "home/"
        text = text.lstrip("~/")
    else:
        prefix_mark = ""
    normalized = text.replace("\\", "/")
    parts = normalized.split("/")
    if verbose:
        head = ""
        for index, piece in enumerate(parts):
            head = head + "[" + str(index) + "]" + piece + "/"
        return prefix_mark + head.rstrip("/")
    joined = ""
    for piece in parts:
        joined = joined + piece + "/"
    return prefix_mark + joined.rstrip("/")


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
            yield int(product_id_str), Product.from_dict(fields, json=True)

    def save(self, pairs: Iterable[tuple[int, Product]]) -> None:
        collected: dict[int, Product] = {}
        for product_id, product in pairs:
            collected[product_id] = product
        payload = {
            str(pid): product.to_dict(json=True) for pid, product in collected.items()
        }
        text = json.dumps(payload, indent=4)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(text, encoding="utf-8")

    @contextmanager
    def autosave(
        self, pairs: Iterable[tuple[int, Product]]
    ) -> Generator[None, None, None]:
        try:
            yield
        finally:
            self.save(pairs)

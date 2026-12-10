from argparse import ArgumentParser
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Final

from .constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from .crud import ProductCrud
from .enumerations import Command
from .models.product import NAME_KEY, PRICE_KEY, QUANTITY_KEY
from .storage import FileStorage
from .table_render import TableRenderStr


PROMPT: Final[str] = "admin> "

HELP_TEXT: Final[str] = """Available commands:
  help                                       show this message
  exit                                       leave the console
  show                                       print the whole store as a table
  create <name...> <price> <quantity>        add a product, print its new id
  read <id>                                  print the product with that id
  update <id> <name...> <price> <quantity>   overwrite that product's fields
  delete <id>                                remove the product with that id
  stats                                      print call statistics of the CRUD commands
  count                                      print the number of products in the store

For create and update the price and quantity are the last two words of the
line; everything before them is the product name, so it may contain spaces
(for example "Gibson SG Junior") and needs no quoting."""


def _parse_product_fields(words: list[str]) -> dict[str, object]:
    return {
        NAME_KEY: " ".join(words[:-2]),
        PRICE_KEY: Decimal(words[-2]),
        QUANTITY_KEY: int(words[-1]),
    }


def _parse_storage_path() -> Path:
    parser = ArgumentParser(description="Admin console for a product store.")
    parser.add_argument("path", help="JSON file that keeps the store")
    return Path(parser.parse_args().path)


def run_command(product_crud: ProductCrud, line: str) -> bool:
    words = line.split()
    if not words:
        print(f"{line!r} is not a command")
        return True

    verb = words[0]
    args = words[1:]

    if verb == Command.HELP:
        if args:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        print(HELP_TEXT)
        return True

    if verb == Command.EXIT:
        if args:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        return False

    if verb == Command.SHOW:
        if args:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        table = TableRenderStr.render_table(product_crud, TABLE_HEADERS_PRODUCT)
        print(table)
        return True

    if verb == Command.STATS:
        if args:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        table = TableRenderStr.render_table(
            product_crud.command_name_to_stat.items(), TABLE_HEADERS_STATS
        )
        print(table)
        return True

    if verb == Command.COUNT:
        if args:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        print(len(product_crud))
        return True

    if verb == Command.CREATE:
        if len(args) < 3:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        fields = _parse_product_fields(args)
        new_id = product_crud.create_product(fields)
        print(new_id)
        return True

    if verb == Command.READ:
        if len(args) != 1:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        product_id = int(args[0])
        print(str(product_crud.read_product(product_id)))
        return True

    if verb == Command.UPDATE:
        if len(args) < 4:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        product_id = int(args[0])
        fields = _parse_product_fields(args[1:])
        product = product_crud.update_product(product_id, fields)
        print(str(product))
        return True

    if verb == Command.DELETE:
        if len(args) != 1:
            print(f"{line!r} names a command but its arguments are invalid")
            return True
        product_id = int(args[0])
        deleted = product_crud.delete_product(product_id)
        print(deleted)
        return True

    print(f"{line!r} is not a command")
    return True


def main(path: Path) -> None:
    storage = FileStorage(path)
    product_crud = ProductCrud.from_pairs(storage.load())
    running = True

    with storage.autosave(product_crud):
        while running:
            line = input(PROMPT).strip()
            try:
                running = run_command(product_crud, line)
            except (KeyError, ValueError, InvalidOperation) as error:
                print(f"command {line!r} led to an error: {error}")


if __name__ == "__main__":
    main(_parse_storage_path())

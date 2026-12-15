from argparse import ArgumentParser
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Final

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


def _parse_product_fields(
    name_parts: list[str], price: str, quantity: str
) -> dict[str, Any]:
    return {
        NAME_KEY: " ".join(name_parts),
        PRICE_KEY: Decimal(price),
        QUANTITY_KEY: int(quantity),
    }


def _run_crud_command(
    product_crud: ProductCrud, command: Command, arguments: list[str]
) -> bool:
    match command, arguments:
        case Command.CREATE, [*name_parts, price, quantity] if name_parts:
            fields = _parse_product_fields(name_parts, price, quantity)
            print(product_crud.create_product(fields))

        case Command.READ, [raw_id]:
            print(product_crud.read_product(int(raw_id)))

        case Command.UPDATE, [raw_id, *name_parts, price, quantity] if name_parts:
            product_id = int(raw_id)
            fields = _parse_product_fields(name_parts, price, quantity)
            print(product_crud.update_product(product_id, fields))

        case Command.DELETE, [raw_id]:
            print(product_crud.delete_product(int(raw_id)))

        case _:
            return False

    return True


def run_command(product_crud: ProductCrud, line: str) -> bool:
    parts = line.split()

    if not parts or parts[0] not in {item.value for item in Command}:
        print(f"{line!r} is not a command")
        return True

    verb, *arguments = parts
    command = Command(verb)

    match command, arguments:
        case Command.EXIT, []:
            return False

        case Command.HELP, []:
            print(HELP_TEXT)

        case Command.SHOW, []:
            print(TableRenderStr.render_table(product_crud, TABLE_HEADERS_PRODUCT))

        case Command.STATS, []:
            stats = product_crud.command_name_to_stat
            print(TableRenderStr.render_table(stats.items(), TABLE_HEADERS_STATS))

        case Command.COUNT, []:
            print(len(product_crud))

        case _:
            if not _run_crud_command(product_crud, command, arguments):
                print(f"{line!r} names a command but its arguments are invalid")

    return True


def _parse_storage_path() -> Path:
    parser = ArgumentParser(description="Admin console for a product store.")
    parser.add_argument("path", help="JSON file that keeps the store")

    return Path(parser.parse_args().path)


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

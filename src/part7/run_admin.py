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


def run_command(product_crud: ProductCrud, line: str) -> bool:
    parts = line.split()
    if not parts:
        print(f"{line!r} is not a command")
        return True

    cmd = parts[0]
    n = len(parts)

    if cmd == Command.HELP and n == 1:
        print(HELP_TEXT)
        return True

    if cmd == Command.EXIT and n == 1:
        return False

    if cmd == Command.SHOW and n == 1:
        print(TableRenderStr.render_table(product_crud, TABLE_HEADERS_PRODUCT))
        return True
    if cmd == Command.COUNT:
        if n == 1:
            print(len(product_crud))
        elif n != 1:
            print(f"{line!r} names a command but its arguments are invalid")
        return True

    if cmd == Command.STATS and n == 1:
        print(
            TableRenderStr.render_table(
                product_crud.command_name_to_stat.items(), TABLE_HEADERS_STATS
            )
        )
        return True

    if cmd == Command.READ and n == 2:
        print(product_crud.read_product(int(parts[1])))
        return True

    if cmd == Command.DELETE and n == 2:
        print(product_crud.delete_product(int(parts[1])))
        return True

    if cmd == Command.CREATE and n >= 4:
        price = Decimal(parts[-2])
        quantity = int(parts[-1])
        fields = {
            NAME_KEY: " ".join(parts[1:-2]),
            PRICE_KEY: price,
            QUANTITY_KEY: quantity,
        }
        print(product_crud.create_product(fields))
        return True

    if cmd == Command.UPDATE and n >= 5:
        product_id = int(parts[1])
        price = Decimal(parts[-2])
        quantity = int(parts[-1])
        fields = {
            NAME_KEY: " ".join(parts[2:-2]),
            PRICE_KEY: price,
            QUANTITY_KEY: quantity,
        }
        print(product_crud.update_product(product_id, fields))
        return True

    if cmd in Command:
        print(f"{line!r} names a command but its arguments are invalid")

    else:
        print(f"{line!r} is not a command")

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

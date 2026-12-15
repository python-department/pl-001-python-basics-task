import argparse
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
HELP_TEXT: Final[str] = (
    "Available commands:\n"
    "  help                                       show this message\n"
    "  exit                                       leave the console\n"
    "  show                                       print the whole store as a table\n"
    "  create <name...> <price> <quantity>        add a product, print its new id\n"
    "  read <id>                                  print the product with that id\n"
    "  update <id> <name...> <price> <quantity>   overwrite that product's fields\n"
    "  delete <id>                                remove the product with that id\n"
    "  stats                                      print call statistics of the CRUD commands\n"
    "  count                                      print the number of products in the store\n"
    "\n"
    "For create and update the price and quantity are the last two words of the\n"
    "line; everything before them is the product name, so it may contain spaces\n"
    '(for example "Gibson SG Junior") and needs no quoting.'
)


def _parse_product_fields(args: list[str]) -> dict[str, object]:
    name = " ".join(args[:-2])
    price = Decimal(args[-2])
    quantity = int(args[-1])
    return {
        NAME_KEY: name,
        PRICE_KEY: price,
        QUANTITY_KEY: quantity,
    }


def run_command(product_crud: ProductCrud, line: str) -> bool:
    words = line.split()

    if not words:
        print(f"{line!r} is not a command")
        return True

    command = words[0]

    match words:
        case ["help"]:
            print(HELP_TEXT)
            return True
        case ["exit"]:
            return False
        case ["show"]:
            print(
                TableRenderStr.render_table(
                    product_crud,
                    TABLE_HEADERS_PRODUCT,
                )
            )
            return True
        case ["stats"]:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat.items(),
                    TABLE_HEADERS_STATS,
                )
            )
            return True
        case ["count"]:
            print(len(product_crud))
            return True
        case ["read", product_id]:
            product = product_crud.read_product(int(product_id))
            print(product)
            return True
        case ["delete", product_id]:
            deleted_id = product_crud.delete_product(int(product_id))
            print(deleted_id)
            return True
        case ["update", product_id, *args] if len(args) >= 3:
            product = product_crud.update_product(
                int(product_id),
                _parse_product_fields(args),
            )
            print(product)
            return True
        case ["create", *args] if len(args) >= 3:
            new_id = product_crud.create_product(_parse_product_fields(args))
            print(new_id)
            return True
        case _:
            if command in Command:
                print(f"{line!r} names a command but its arguments are invalid")
            else:
                print(f"{line!r} is not a command")
            return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()

    storage = FileStorage(args.path)
    product_crud = ProductCrud.from_pairs(storage.load())

    running = True
    with storage.autosave(product_crud):
        while running:
            line = input(PROMPT).strip()
            try:
                running = run_command(product_crud, line)
            except (ValueError, InvalidOperation):
                print(f"{line!r} names a command but its arguments are invalid")


if __name__ == "__main__":
    main()

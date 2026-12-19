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

    command_word = parts[0]

    if command_word not in Command:
        print(f"{line!r} is not a command")
        return True

    command = Command(command_word)

    if command == Command.HELP:
        if len(parts) != 1:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True
        print(HELP_TEXT)

    elif command == Command.EXIT:
        if len(parts) != 1:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True
        return False

    elif command == Command.SHOW:
        if len(parts) != 1:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True
        print(
            TableRenderStr.render_table(
                product_crud,
                TABLE_HEADERS_PRODUCT,
            )
        )

    elif command == Command.STATS:
        if len(parts) != 1:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True
        print(
            TableRenderStr.render_table(
                product_crud.command_name_to_stat.items(),
                TABLE_HEADERS_STATS,
            )
        )

    elif command == Command.COUNT:
        if len(parts) != 1:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True
        print(len(product_crud))

    elif command == Command.CREATE:
        if len(parts) < 4:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True

        name = " ".join(parts[1:-2])
        price = Decimal(parts[-2])
        quantity = int(parts[-1])

        product_id = product_crud.create_product({
            NAME_KEY: name,
            PRICE_KEY: price,
            QUANTITY_KEY: quantity,
        })
        print(product_id)

    elif command == Command.READ:
        if len(parts) != 2:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True

        product_id = int(parts[1])
        print(str(product_crud.read_product(product_id)))

    elif command == Command.UPDATE:
        if len(parts) < 5:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True

        product_id = int(parts[1])
        name = " ".join(parts[2:-2])
        price = Decimal(parts[-2])
        quantity = int(parts[-1])

        product = product_crud.update_product(
            product_id,
            {
                NAME_KEY: name,
                PRICE_KEY: price,
                QUANTITY_KEY: quantity,
            },
        )
        print(str(product))

    elif command == Command.DELETE:
        if len(parts) != 2:
            print(
                f"{line!r} names a command but its arguments "
                "are invalid"
            )
            return True

        product_id = int(parts[1])
        print(product_crud.delete_product(product_id))

    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", help="path to the JSON storage file")
    args = parser.parse_args()

    file_storage = FileStorage(Path(args.path))
    product_crud = ProductCrud.from_pairs(file_storage.load())

    with file_storage.autosave(product_crud):
        running = True
        while running:
            line = input(PROMPT).strip()
            try:
                running = run_command(product_crud, line)
            except (ValueError, InvalidOperation, KeyError) as exc:
                print(exc)


if __name__ == "__main__":
    main()
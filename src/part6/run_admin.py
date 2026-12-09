from decimal import Decimal, InvalidOperation
from typing import Final

from .constants import (
    TABLE_HEADERS_PRODUCT,
    TABLE_HEADERS_STATS,
)
from .crud import ProductCrud
from .enumerations import Command
from .models.product import (
    NAME_KEY,
    PRICE_KEY,
    QUANTITY_KEY,
)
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

For create and update the price and quantity are the last two words of the
line; everything before them is the product name, so it may contain spaces
(for example "Gibson SG Junior") and needs no quoting."""


def run_command(
    product_crud: ProductCrud,
    line: str,
) -> bool:

    parts = line.split()

    if not parts:
        print(f"{line!r} is not a command")
        return True

    command = parts[0]

    if command == Command.HELP and len(parts) == 1:
        print(HELP_TEXT)

    elif command == Command.EXIT and len(parts) == 1:
        return False

    elif command == Command.SHOW and len(parts) == 1:
        print(
            TableRenderStr.render_table(
                product_crud.id_to_product,
                TABLE_HEADERS_PRODUCT,
            )
        )

    elif command == Command.STATS and len(parts) == 1:
        print(
            TableRenderStr.render_table(
                product_crud.command_name_to_stat,
                TABLE_HEADERS_STATS,
            )
        )

    elif command == Command.CREATE and len(parts) >= 4:
        fields = {
            NAME_KEY: " ".join(parts[1:-2]),
            PRICE_KEY: Decimal(parts[-2]),
            QUANTITY_KEY: int(parts[-1]),
        }

        print(product_crud.create_product(fields))

    elif command == Command.READ and len(parts) == 2:
        product_id = int(parts[1])
        print(product_crud.read_product(product_id))

    elif command == Command.UPDATE and len(parts) >= 5:
        product_id = int(parts[1])

        fields = {
            NAME_KEY: " ".join(parts[2:-2]),
            PRICE_KEY: Decimal(parts[-2]),
            QUANTITY_KEY: int(parts[-1]),
        }

        print(product_crud.update_product(product_id, fields))

    elif command == Command.DELETE and len(parts) == 2:
        product_id = int(parts[1])
        print(product_crud.delete_product(product_id))

    elif command in {item.value for item in Command}:
        print(f"{line!r} names a command but its arguments are invalid")

    else:
        print(f"{line!r} is not a command")

    return True


def main() -> None:
    product_crud = ProductCrud()
    running = True

    while running:
        line = input(PROMPT).strip()

        try:
            running = run_command(product_crud, line)

        except (KeyError, ValueError, InvalidOperation) as error:
            print(f"command {line!r} led to an error: {error}")


if __name__ == "__main__":
    main()

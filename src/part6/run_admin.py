from decimal import Decimal, InvalidOperation
from typing import Any, Final

from .constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from .crud import ProductCrud
from .enumerations import Command
from .models.product import NAME_KEY, PRICE_KEY, QUANTITY_KEY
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


def parse_product_data(fields: list[str]) -> dict[str, Any]:
    return {
        NAME_KEY: " ".join(fields[:-2]),
        PRICE_KEY: Decimal(fields[-2]),
        QUANTITY_KEY: int(fields[-1]),
    }


def run_command(product_crud: ProductCrud, line: str) -> bool:
    words = line.split()

    match words:
        case [Command.HELP]:
            print(HELP_TEXT)

        case [Command.EXIT]:
            return False

        case [Command.STATS]:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat,
                    TABLE_HEADERS_STATS,
                )
            )

        case [Command.SHOW]:
            print(
                TableRenderStr.render_table(
                    product_crud.id_to_product,
                    TABLE_HEADERS_PRODUCT,
                )
            )

        case [Command.CREATE, *fields] if len(fields) >= 3:
            product_data = parse_product_data(fields)

            print(product_crud.create_product(product_data))

        case [Command.READ, product_id]:
            print(product_crud.read_product(int(product_id)))

        case [Command.UPDATE, *fields] if len(fields) >= 4:
            id = int(fields[0])
            product_data = parse_product_data(fields[1:])

            print(
                product_crud.update_product(
                    id,
                    product_data,
                )
            )

        case [Command.DELETE, product_id]:
            print(product_crud.delete_product(int(product_id)))

        case _:
            if words and words[0] in {command.value for command in Command}:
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

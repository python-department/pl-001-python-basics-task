from decimal import Decimal, InvalidOperation
from typing import Final

from .constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from .crud import ProductCrud
from .enumerations import Command
from .models.product import NAME_KEY, PRICE_KEY, QUANTITY_KEY
from .table_render import TableRenderStr


# Text shown before each line of console input is read.
PROMPT: Final[str] = "admin> "

# Command reference printed by the ``help`` command, one command per line.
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
(for example "Gibson SG Junior") and needs no quoting.
"""


def run_command(product_crud: ProductCrud, line: str) -> bool:
    splitted_line = line.split()

    if not splitted_line:
        print(f"'{line}' is not a command")
        return True
    command = splitted_line.pop(0)
    match command:
        case Command.HELP if not splitted_line:
            print(HELP_TEXT)
            return True
        case Command.EXIT if not splitted_line:
            return False
        case Command.SHOW if not splitted_line:
            print(
                TableRenderStr.render_table(
                    product_crud.id_to_product, TABLE_HEADERS_PRODUCT
                )
            )
            return True
        case Command.STATS if not splitted_line:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat, TABLE_HEADERS_STATS
                )
            )
            return True
        case Command.CREATE if len(splitted_line) >= 3:
            print(
                product_crud.create_product(
                    {
                        NAME_KEY: " ".join(splitted_line[:-2]),
                        PRICE_KEY: Decimal(splitted_line[-2]),
                        QUANTITY_KEY: int(splitted_line[-1]),
                    }
                )
            )
            return True
        case Command.UPDATE if len(splitted_line) >= 4:
            print(
                product_crud.update_product(
                    int(splitted_line[0]),
                    {
                        NAME_KEY: " ".join(splitted_line[1:-2]),
                        PRICE_KEY: Decimal(splitted_line[-2]),
                        QUANTITY_KEY: int(splitted_line[-1]),
                    },
                )
            )
            return True
        case Command.READ if len(splitted_line) == 1:
            print(product_crud.read_product(int(splitted_line[0])))
            return True
        case Command.DELETE if len(splitted_line) == 1:
            print(product_crud.delete_product(int(splitted_line[0])))
            return True
        case _:
            if command in Command:
                print(f"{line!r} names a command but its arguments are invalid")
            else:
                print(f"{line!r} is not a command")
            return True


def main() -> None:
    """Run the admin console until the ``exit`` command is entered.

    A single empty :class:`~src.part6.crud.ProductCrud` store is
    created and kept in memory for the whole session. Each iteration reads
    one line from stdin, strips its surrounding whitespace and hands it to
    :func:`run_command`. A ``KeyError``, ``ValueError`` or
    ``decimal.InvalidOperation`` raised by the command is caught here and
    reported with the line that caused it, without stopping the loop.
    """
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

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
(for example "Gibson SG Junior") and needs no quoting.
"""


def build_fields(name_words: list[str], price: str, quantity: str) -> dict[str, Any]:
    return {
        NAME_KEY: " ".join(name_words),
        PRICE_KEY: Decimal(price),
        QUANTITY_KEY: int(quantity),
    }


def run_command(product_crud: ProductCrud, line: str) -> bool:
    splitted_line = line.split()

    if not splitted_line:
        print(f"{line!r} is not a command")
        return True

    match splitted_line:
        case [Command.HELP]:
            print(HELP_TEXT)
        case [Command.EXIT]:
            return False
        case [Command.SHOW]:
            print(
                TableRenderStr.render_table(
                    product_crud.id_to_product, TABLE_HEADERS_PRODUCT
                )
            )
        case [Command.STATS]:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat, TABLE_HEADERS_STATS
                )
            )
        case [Command.CREATE, *word_in_name, str_price, str_quantity] if word_in_name:
            print(
                product_crud.create_product(
                    build_fields(word_in_name, str_price, str_quantity)
                )
            )
        case [Command.UPDATE, str_id, *word_in_name, str_price, str_quantity] if (
            word_in_name
        ):
            print(
                product_crud.update_product(
                    int(str_id), build_fields(word_in_name, str_price, str_quantity)
                )
            )
        case [Command.READ, str_id]:
            print(product_crud.read_product(int(str_id)))
        case [Command.DELETE, str_id]:
            print(product_crud.delete_product(int(str_id)))
        case _:
            if splitted_line[0] in Command:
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

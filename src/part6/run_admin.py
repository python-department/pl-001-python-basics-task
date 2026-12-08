from decimal import InvalidOperation
from typing import Final

from .constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from .crud import ProductCrud
from .enumerations import Command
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


def run_command(product_crud: ProductCrud, line: str) -> bool:
    words = line.split()
    match words:
        case [Command.HELP]:
            print(HELP_TEXT)
            return True

        case [Command.EXIT]:
            return False

        case [Command.SHOW]:
            print(
                TableRenderStr.render_table(
                    product_crud.id_to_product, TABLE_HEADERS_PRODUCT
                )
            )
            return True

        case [Command.STATS]:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat, TABLE_HEADERS_STATS
                )
            )
            return True

        case [Command.CREATE, *args] if len(args) >= 3:
            name = " ".join(words[1:-2])
            price = args[-2]
            quantity = args[-1]
            pocket_id = product_crud.create_product(
                {"name": name, "price": price, "quantity": quantity}
            )
            print(pocket_id)
            return True

        case [Command.READ, id_num]:
            pocket_read = product_crud.read_product(int(id_num))
            print(pocket_read)
            return True

        case [Command.UPDATE, *args] if len(args) >= 4:
            id_num = args[0]
            name = " ".join(words[2:-2])
            price = args[-2]
            quantity = args[-1]
            pocket_update = product_crud.update_product(
                int(id_num), {"name": name, "price": price, "quantity": quantity}
            )
            print(pocket_update)
            return True

        case [Command.DELETE, id_num]:
            pocket_id = product_crud.delete_product(int(id_num))
            print(pocket_id)
            return True

        case _:
            sentance = " ".join(words)
            if sentance != "" and words[0] in Command:
                print(f"{sentance!r} names a command but its arguments are invalid")
            elif sentance == "":
                return True
            else:
                print(f"{sentance!r} is not a command")
            return True
    return False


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

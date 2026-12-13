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

        case [Command.COUNT]:
            print(len(product_crud))
            return True

        case [Command.STATS]:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat.items(),
                    TABLE_HEADERS_STATS,
                )
            )

        case [Command.SHOW]:
            print(
                TableRenderStr.render_table(
                    product_crud,
                    TABLE_HEADERS_PRODUCT,
                )
            )
            return True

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


def _parse_storage_path() -> Path:
    """Read the path to the storage file from the command line.

    Returns:
        The only, required command line argument as a path.

    Raises:
        SystemExit: If the argument is missing or there are extra ones, after
            the usage notice is printed to stderr; also after ``--help``.
    """
    parser = ArgumentParser(description="Admin console for a product store.")
    parser.add_argument("path", help="JSON file that keeps the store")

    return Path(parser.parse_args().path)


def main(path: Path) -> None:
    """Run the admin console until the ``exit`` command is entered.

    A single :class:`~src.part7.crud.ProductCrud` store is built from
    the products that a :class:`~src.part7.storage.FileStorage` loads
    from the file. Each iteration reads one line from stdin, strips its
    surrounding whitespace and hands it to :func:`run_command`. A
    ``KeyError``, ``ValueError`` or ``decimal.InvalidOperation`` raised by the
    command is caught here and reported with the line that caused it, without
    stopping the loop.

    The store is written back to the file when the loop is left, whether by
    ``exit`` or by an exception such as ``KeyboardInterrupt``.

    Args:
        path: The path to the JSON file that keeps the store.

    Raises:
        OSError: If the storage file cannot be read or written.
        KeyError: If the file lacks a field of a product, or repeats a product
            name.
        ValueError: If the file is not valid JSON or holds a rejected value.
        decimal.InvalidOperation: If a price in the file is not a number.
        EOFError: If stdin ends before ``exit`` is entered.
    """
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

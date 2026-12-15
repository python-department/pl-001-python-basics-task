"""Interactive admin console for the part7 in-memory product store.

Running this module as
``python -m src.part7.run_admin <path to a JSON file>`` starts a
read-eval-print loop over a single
:class:`~src.part7.crud.ProductCrud` store. The store is loaded from the
file at startup, lives in memory during the session and is saved back to the
file when the loop is left, with
:class:`~src.part7.storage.FileStorage`. A missing or empty file gives an
empty store. Every line typed at the prompt is stripped of surrounding
whitespace and matched against the commands of
:class:`~src.part7.enumerations.Command`:

* ``help`` -- print the list of commands and what each one does;
* ``exit`` -- leave the loop and end the program;
* ``show`` -- print the whole store as a text table;
* ``create <name...> <price> <quantity>`` -- add a product and print its id;
* ``read <id>`` -- print one product;
* ``update <id> <name...> <price> <quantity>`` -- overwrite a product and
  print its new state;
* ``delete <id>`` -- remove a product and print its id;
* ``stats`` -- print how many times each CRUD command succeeded and failed,
  with its success rate, as a text table;
* ``count`` -- print the number of products in the store.

For ``create`` and ``update`` the price and quantity are always the last
two words of the line; everything between the verb (and, for ``update``,
the id) and those two words is joined with single spaces into the
product name, so a multi-word name such as ``Gibson SG Junior`` needs no
quoting.

The four CRUD commands forward to the methods of the store, which issues the
identifiers of new products itself. ``read`` and ``update`` print the product
as its string form, and the tables of ``show`` and ``stats`` are drawn by
:class:`~src.part7.table_render.TableRenderStr`. The counters behind
``stats`` are collected by the store
(:attr:`~src.part7.crud.ProductCrud.command_name_to_stat`); a command
whose arguments do not parse never reaches it and is not counted.

No bad line stops the loop; of all the commands only ``exit`` does. An empty
line, or one whose first word is not a known verb, prints an "is not a
command" notice. A line that starts with a known verb but carries the wrong
number of arguments for it prints a distinct "arguments are invalid" notice.
When a command fails -- an id, price or quantity argument that will not
parse, an unknown id, a name that is already taken, a value the product model
refuses -- the console prints that the command led to an error, followed by
the text of the exception. In all these cases the store is left unchanged.
"""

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


PROMPT: Final[str] = ">>> "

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


def run_command(
    product_crud: ProductCrud,
    line: str,
) -> bool:
    parts = line.split()

    if not parts:
        print(f"{line!r} is not a command")
        return True

    try:
        command = Command(parts[0])
    except ValueError:
        print(f"{line!r} is not a command")
        return True

    arguments = parts[1:]

    if command is Command.HELP:
        if arguments:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        print(HELP_TEXT)
        return True

    if command is Command.EXIT:
        if arguments:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        return False

    if command is Command.SHOW:
        if arguments:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        print(
            TableRenderStr.render_table(
                product_crud,
                TABLE_HEADERS_PRODUCT,
            )
        )
        return True

    if command is Command.CREATE:
        if len(arguments) < 3:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        fields = {
            NAME_KEY: " ".join(arguments[:-2]),
            PRICE_KEY: Decimal(arguments[-2]),
            QUANTITY_KEY: int(arguments[-1]),
        }

        print(product_crud.create_product(fields))
        return True

    if command is Command.READ:
        if len(arguments) != 1:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        product_id = int(arguments[0])
        print(product_crud.read_product(product_id))
        return True

    if command is Command.UPDATE:
        if len(arguments) < 4:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        product_id = int(arguments[0])

        fields = {
            NAME_KEY: " ".join(arguments[1:-2]),
            PRICE_KEY: Decimal(arguments[-2]),
            QUANTITY_KEY: int(arguments[-1]),
        }

        print(product_crud.update_product(product_id, fields))
        return True

    if command is Command.DELETE:
        if len(arguments) != 1:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        product_id = int(arguments[0])
        print(product_crud.delete_product(product_id))
        return True

    if command is Command.STATS:
        if arguments:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        print(
            TableRenderStr.render_table(
                product_crud.command_name_to_stat.items(),
                TABLE_HEADERS_STATS,
            )
        )
        return True

    if command is Command.COUNT:
        if arguments:
            print(f"{line!r} names a command but its arguments are invalid")
            return True

        print(len(product_crud))
        return True

    return True


def _parse_storage_path() -> Path:
    parser = ArgumentParser(description="Admin console for a product store.")

    parser.add_argument(
        "path",
        help="JSON file that keeps the store",
    )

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

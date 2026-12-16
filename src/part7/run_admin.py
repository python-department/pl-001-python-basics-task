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


# Text shown before each line of console input is read.
PROMPT: Final[str] = "admin> "

# Command reference printed by the ``help`` command, one command per line.
HELP_TEXT: Final[str] = """\
Available commands:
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
(for example "Gibson SG Junior") and needs no quoting.\
"""


def run_command(product_crud: ProductCrud, line: str) -> bool:
    """Parse one console line and carry out the command it names.

    Args:
        product_crud: The product store shared across the session; changed
            by the ``create``, ``update`` and ``delete`` commands.
        line: One line of console input, already stripped of surrounding
            whitespace.

    Returns:
        ``True`` to keep the read-eval-print loop running, or ``False``
        once the ``exit`` command has been seen. A line that is not a
        known command, or that has the wrong number of arguments for its
        command, prints a notice and still returns ``True``.

    Raises:
        KeyError: If the store has no product with the given id, or the
            name is already taken.
        ValueError: If the id or quantity argument is not a base-10 integer,
            the product model rejects a value, or no identifier can be
            issued for a new product.
        decimal.InvalidOperation: If the price argument is not a decimal
            number, or is too large for the product model to round.
    """
    words = line.split()

    if not words:
        print(f"{line!r} is not a command")
        return True

    command = words[0]

    match command:
        case "help" if len(words) == 1:
            print(HELP_TEXT)
            return True

        case "exit" if len(words) == 1:
            return False

        case "show" if len(words) == 1:
            print(
                TableRenderStr.render_table(
                    product_crud,
                    TABLE_HEADERS_PRODUCT,
                )
            )
            return True

        case "stats" if len(words) == 1:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat.items(),
                    TABLE_HEADERS_STATS,
                )
            )
            return True

        case "create" if len(words) >= 4:
            name = " ".join(words[1:-2])
            price = Decimal(words[-2])
            quantity = int(words[-1])

            product_id = product_crud.create_product(
                {
                    NAME_KEY: name,
                    PRICE_KEY: price,
                    QUANTITY_KEY: quantity,
                }
            )
            print(product_id)
            return True

        case "read" if len(words) == 2:
            product_id = int(words[1])
            print(product_crud.read_product(product_id))
            return True

        case "update" if len(words) >= 5:
            product_id = int(words[1])
            name = " ".join(words[2:-2])
            price = Decimal(words[-2])
            quantity = int(words[-1])

            product = product_crud.update_product(
                product_id,
                {
                    NAME_KEY: name,
                    PRICE_KEY: price,
                    QUANTITY_KEY: quantity,
                },
            )
            print(product)
            return True

        case "delete" if len(words) == 2:
            product_id = int(words[1])
            print(product_crud.delete_product(product_id))
            return True

        case "count" if len(words) == 1:
            print(len(product_crud))
            return True

        case _:
            if command in Command:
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

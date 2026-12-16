"""Interactive admin console for the part6 in-memory product store.

Running this module starts a read-eval-print loop over a single
:class:`~src.part6.crud.ProductCrud` store that lives in memory for the
lifetime of the process. Every line typed at the prompt is stripped of
surrounding whitespace and matched against the commands of
:class:`~src.part6.enumerations.Command`:

* ``help`` -- print the list of commands and what each one does;
* ``exit`` -- leave the loop and end the program;
* ``show`` -- print the whole store as a text table;
* ``create <name...> <price> <quantity>`` -- add a product and print its id;
* ``read <id>`` -- print one product;
* ``update <id> <name...> <price> <quantity>`` -- overwrite a product and
  print its new state;
* ``delete <id>`` -- remove a product and print its id;
* ``stats`` -- print how many times each CRUD command succeeded and failed,
  with its success rate, as a text table.

For ``create`` and ``update`` the price and quantity are always the last
two words of the line; everything between the verb (and, for ``update``,
the id) and those two words is joined with single spaces into the
product name, so a multi-word name such as ``Gibson SG Junior`` needs no
quoting.

The four CRUD commands forward to the methods of the store, which issues the
identifiers of new products itself. ``read`` and ``update`` print the product
as its string form, and the tables of ``show`` and ``stats`` are drawn by
:class:`~src.part6.table_render.TableRenderStr`. The counters behind
``stats`` are collected by the store
(:attr:`~src.part6.crud.ProductCrud.command_name_to_stat`); a command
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

from decimal import Decimal, InvalidOperation
from typing import Any, Final

from .constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from .crud import ProductCrud
from .enumerations import Command
from .models.product import NAME_KEY, PRICE_KEY, QUANTITY_KEY
from .table_render import TableRenderStr


# TODO: задайте приглашение и текст справки, см. TASK.md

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
(for example "Gibson SG Junior") and needs no quoting."""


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
    # TODO: реализуйте функцию
    parts = line.split()

    if not parts or parts[0] not in Command:
        print(f"{line!r} is not a command")
        return True

    command = Command(parts[0])

    match command:
        case Command.HELP:
            if len(parts) != 1:
                print(f"{line!r} names a command but its arguments are invalid")
                return True
            print(HELP_TEXT)

        case Command.EXIT:
            if len(parts) != 1:
                print(f"{line!r} names a command but its arguments are invalid")
                return True
            return False

        case Command.SHOW:
            if len(parts) != 1:
                print(f"{line!r} names a command but its arguments are invalid")
                return True
            data = product_crud.id_to_product
            print(TableRenderStr.render_table(data, TABLE_HEADERS_PRODUCT))

        case Command.STATS:
            if len(parts) != 1:
                print(f"{line!r} names a command but its arguments are invalid")
                return True
            stats = product_crud.command_name_to_stat
            print(TableRenderStr.render_table(stats, TABLE_HEADERS_STATS))

        case Command.CREATE:
            if len(parts) < 4:
                print(f"{line!r} names a command but its arguments are invalid")
                return True

            price = Decimal(parts[-2])
            quantity = int(parts[-1])
            name = " ".join(parts[1:-2])
            fields: dict[str, Any] = {
                NAME_KEY: name,
                PRICE_KEY: price,
                QUANTITY_KEY: quantity,
            }
            print(product_crud.create_product(fields))

        case Command.READ:
            if len(parts) != 2:
                print(f"{line!r} names a command but its arguments are invalid")
                return True

            product_id = int(parts[1])
            print(product_crud.read_product(product_id))

        case Command.UPDATE:
            if len(parts) < 5:
                print(f"{line!r} names a command but its arguments are invalid")
                return True

            product_id = int(parts[1])
            price = Decimal(parts[-2])
            quantity = int(parts[-1])
            name = " ".join(parts[2:-2])
            fields = {
                NAME_KEY: name,
                PRICE_KEY: price,
                QUANTITY_KEY: quantity,
            }
            print(product_crud.update_product(product_id, fields))

        case Command.DELETE:
            if len(parts) != 2:
                print(f"{line!r} names a command but its arguments are invalid")
                return True

            product_id = int(parts[1])
            print(product_crud.delete_product(product_id))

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

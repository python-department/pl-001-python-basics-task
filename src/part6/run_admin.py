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


def build_product_fields(
    name_words: list[str], price: str, quantity: str
) -> dict[str, Any]:
    """Build the product fields dictionary from the words of a console line.

    The price is parsed before the quantity, so when both are wrong the
    error belongs to the price.

    Args:
        name_words: The words of the product name, joined with single spaces.
        price: The price word, parsed with :class:`~decimal.Decimal`.
        quantity: The quantity word, parsed with ``int``.

    Returns:
        A dictionary with the ``name``, ``price`` and ``quantity`` keys.

    Raises:
        decimal.InvalidOperation: If ``price`` is not a decimal number.
        ValueError: If ``quantity`` is not a base-10 integer.
    """
    return {
        NAME_KEY: " ".join(name_words),
        PRICE_KEY: Decimal(price),
        QUANTITY_KEY: int(quantity),
    }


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

    match words:
        case [Command.HELP]:
            print(HELP_TEXT)
            return True

        case [Command.EXIT]:
            return False

        case [Command.SHOW]:
            table = TableRenderStr.render_table(
                product_crud.id_to_product, TABLE_HEADERS_PRODUCT
            )
            print(table)
            return True

        case [Command.STATS]:
            table = TableRenderStr.render_table(
                product_crud.command_name_to_stat, TABLE_HEADERS_STATS
            )
            print(table)
            return True

        case [Command.CREATE, *name_words, price, quantity] if name_words:
            fields = build_product_fields(name_words, price, quantity)
            print(product_crud.create_product(fields))
            return True

        case [Command.READ, product_id]:
            print(product_crud.read_product(int(product_id)))
            return True

        case [Command.UPDATE, product_id, *name_words, price, quantity] if name_words:
            print(
                product_crud.update_product(
                    int(product_id),
                    build_product_fields(name_words, price, quantity),
                )
            )
            return True

        case [Command.DELETE, product_id]:
            print(product_crud.delete_product(int(product_id)))
            return True

        case _:
            if words and words[0] in Command:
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

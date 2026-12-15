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


def _print_invalid_line(line: str, known_command: bool) -> None:
    if known_command:
        print(f"{line!r} names a command but its arguments are invalid")
        return
    print(f"{line!r} is not a command")


def _has_valid_argument_count(command: Command, words: list[str]) -> bool:
    exact_counts = {
        Command.HELP: 1,
        Command.EXIT: 1,
        Command.SHOW: 1,
        Command.STATS: 1,
        Command.READ: 2,
        Command.DELETE: 2,
    }
    if command in exact_counts:
        return len(words) == exact_counts[command]
    if command is Command.CREATE:
        return len(words) >= 4
    return len(words) >= 5


def _create_product(product_crud: ProductCrud, words: list[str]) -> None:
    name = " ".join(words[1:-2])
    price = Decimal(words[-2])
    quantity = int(words[-1])
    product_id = product_crud.create_product(
        {"name": name, "price": price, "quantity": quantity}
    )
    print(product_id)


def _update_product(product_crud: ProductCrud, words: list[str]) -> None:
    product_id = int(words[1])
    price = Decimal(words[-2])
    quantity = int(words[-1])
    name = " ".join(words[2:-2])
    product = product_crud.update_product(
        product_id,
        {"name": name, "price": price, "quantity": quantity},
    )
    print(product)


def _execute_command(
    product_crud: ProductCrud,
    command: Command,
    words: list[str],
) -> bool:
    if command is Command.HELP:
        print(HELP_TEXT)
    elif command is Command.EXIT:
        return False
    elif command is Command.SHOW:
        print(
            TableRenderStr.render_table(
                product_crud.id_to_product,
                TABLE_HEADERS_PRODUCT,
            )
        )
    elif command is Command.STATS:
        print(
            TableRenderStr.render_table(
                product_crud.command_name_to_stat,
                TABLE_HEADERS_STATS,
            )
        )
    elif command is Command.CREATE:
        _create_product(product_crud, words)
    elif command is Command.READ:
        print(product_crud.read_product(int(words[1])))
    elif command is Command.UPDATE:
        _update_product(product_crud, words)
    else:
        print(product_crud.delete_product(int(words[1])))
    return True


def run_command(product_crud: ProductCrud, line: str) -> bool:

    words = line.split()
    command = next(
        (item for item in Command if words and item.value == words[0]),
        None,
    )
    if command is None:
        _print_invalid_line(line, False)
        return True
    if not _has_valid_argument_count(command, words):
        _print_invalid_line(line, True)
        return True
    return _execute_command(product_crud, command, words)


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

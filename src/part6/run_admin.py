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
from .models.product import NAME_KEY, PRICE_KEY, QUANTITY_KEY
from .table_render import TableRenderStr


PROMPT: Final[str] = "admin> "

TABUL: Final[int] = 45
INDENT: Final[str] = "  "

HELP_TEXT: Final[str] = (
    "Available commands:\n"
    + (INDENT + "help").ljust(TABUL)
    + "show this message\n"
    + (INDENT + "exit").ljust(TABUL)
    + "leave the console\n"
    + (INDENT + "show").ljust(TABUL)
    + "print the whole store as a table\n"
    + (INDENT + "create <name...> <price> <quantity>").ljust(TABUL)
    + "add a product, print its new id\n"
    + (INDENT + "read <id>").ljust(TABUL)
    + "print the product with that id\n"
    + (INDENT + "update <id> <name...> <price> <quantity>").ljust(TABUL)
    + "overwrite that product's fields\n"
    + (INDENT + "delete <id>").ljust(TABUL)
    + "remove the product with that id\n"
    + (INDENT + "stats").ljust(TABUL)
    + "print call statistics of the CRUD commands\n"
    + "\n"
    + "For create and update the price and quantity are the last two words of the\n"
    + "line; everything before them is the product name, so it may contain spaces\n"
    + '(for example "Gibson SG Junior") and needs no quoting.'
)


def run_command(product_crud: ProductCrud, line: str) -> bool:

    line_array = line.split()

    match line_array:
        case ["exit"]:
            return False
        case ["help"]:
            print(HELP_TEXT)
            return True
        case ["show"]:
            print(
                TableRenderStr.render_table(
                    product_crud.id_to_product, TABLE_HEADERS_PRODUCT
                )
            )
            return True
        case ["stats"]:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat, TABLE_HEADERS_STATS
                )
            )
            return True
        case ["create", *name, price_str, quantity_str] if name:
            name_ = " ".join(name)
            price = Decimal(price_str)
            quantity = int(quantity_str)
            fields = {NAME_KEY: name_, PRICE_KEY: price, QUANTITY_KEY: quantity}

            print(product_crud.create_product(fields))
            return True

        case ["read", product_id_str]:
            product_id = int(product_id_str)
            print(product_crud.read_product(product_id))
            return True

        case ["update", product_id_str, *name, price_str, quantity_str] if name:
            product_id = int(product_id_str)
            name_ = " ".join(name)
            price = Decimal(price_str)
            quantity = int(quantity_str)
            fields = {NAME_KEY: name_, PRICE_KEY: price, QUANTITY_KEY: quantity}

            print(product_crud.update_product(product_id, fields))
            return True

        case ["delete", product_id_str]:
            product_id = int(product_id_str)
            print(product_crud.delete_product(product_id))
            return True

        case _:
            known_commands = {
                "help",
                "exit",
                "show",
                "create",
                "read",
                "update",
                "delete",
                "stats",
            }
            if line_array and line_array[0] in known_commands:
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

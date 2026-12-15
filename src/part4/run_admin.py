# """Interactive admin console for the part4 in-memory product store.

# Running this module starts a read-eval-print loop over a single product
# store that lives in memory for the lifetime of the process. Every line
# typed at the prompt is stripped of surrounding whitespace and matched,
# with a ``match`` statement, against the set of known commands:

# * ``help`` -- print the list of commands and what each one does;
# * ``exit`` -- leave the loop and end the program;
# * ``show`` -- print the whole store as a text table;
# * ``create <name...> <price> <quantity>`` -- add a product;
# * ``read <id>`` -- print one product;
# * ``update <id> <name...> <price> <quantity>`` -- overwrite a product;
# * ``delete <id>`` -- remove a product.

# For ``create`` and ``update`` the price and quantity are always the last
# two words of the line; everything between the verb (and, for ``update``,
# the id) and those two words is joined with single spaces into the
# product name, so a multi-word name such as ``Gibson SG Junior`` needs no
# quoting.

# The four CRUD commands forward to :mod:`src.part4.crud`; whatever
# that call returns is printed unless it is ``None``. A line whose first
# word is not a known verb, or that carries the wrong number of arguments
# for its verb, prints an "is not a command" notice. A line that names a
# command correctly but whose price or quantity argument will not parse
# prints a distinct "arguments are invalid" notice. Either way the store
# is left untouched and the loop keeps running; only ``exit`` stops it.
# """

# from decimal import Decimal, InvalidOperation
# from typing import Final

# from .crud import (
#     create_product,
#     delete_product,
#     read_product,
#     update_product,
# )
# from .storage import NAME_KEY, PRICE_KEY, QUANTITY_KEY, Product
# from .utils import get_storage_str_representation


# # TODO: задайте приглашение и текст справки (используйте своё решение части 3)
# PROMPT: Final[str] = "admin> "
# HELP_TEXT: Final[str] = """Available commands:
#   help                                       show this message
#   exit                                       leave the console
#   show                                       print the whole store as a table
#   create <name...> <price> <quantity>        add a product, print its new id
#   read <id>                                  print the product with that id
#   update <id> <name...> <price> <quantity>   overwrite that product's fields
#   delete <id>                                remove the product with that id

# For create and update the price and quantity are the last two words of the
# line; everything before them is the product name, so it may contain spaces
# (for example "Gibson SG Junior") and needs no quoting."""


# def show_help() -> None:
#     """Print the command reference to stdout.

#     The text is the module-level :data:`HELP_TEXT` constant, printed as
#     is: a heading, one line per command with a short description, and a
#     note on how multi-word names are parsed.
#     """
#     # TODO: реализуйте функцию (используйте своё решение части 3)
#     print(HELP_TEXT)


# def print_result(result: object) -> None:
#     """Print a CRUD result to stdout unless it is ``None``.

#     Args:
#         result: The value returned by a CRUD operation. ``None`` means the
#             operation already reported its own failure, so nothing is
#             printed in that case.
#     """
#     # TODO: реализуйте функцию (используйте своё решение части 3)
#     if result is not None:
#         print(result)


# def run_command(
#     storage: dict[str, Product], product_names: set[str], line: str
# ) -> bool:
#     """Parse one console line and carry out the command it names.

#     Args:
#         storage: The product store shared across the session; mutated in
#             place by the ``create``, ``update`` and ``delete`` commands.
#         product_names: The normalised names already in ``storage``; kept
#             in sync by the ``create``, ``update`` and ``delete`` commands.
#         line: One line of console input, already stripped of surrounding
#             whitespace.

#     Returns:
#         ``True`` to keep the read-eval-print loop running, or ``False``
#         once the ``exit`` command has been seen. A line that is not a
#         known command prints a notice and still returns ``True``.

#     Raises:
#         ValueError: If the quantity argument of a CRUD command does not
#             parse as a base-10 integer.
#         decimal.InvalidOperation: If the price argument of ``create`` or
#             ``update`` does not parse as a decimal number.
#     """
#     # TODO: реализуйте функцию
#     parts = line.split()
#     if not parts:
#         print(f"'{line}' is not a command")
#         return True

#     actions = parts[0]

#     match actions:
#         case "help" if len(parts) == 1:
#             show_help()
#             return True

#         case "exit" if len(parts) == 1:
#             return False

#         case "show" if len(parts) == 1:
#             print_result(get_storage_str_representation(storage))
#             return True

#         case "create" if len(parts) >= 4:
#             name = " ".join(parts[1:-2])
#             price = Decimal(parts[-2])
#             quantity = int(parts[-1])
#             fields = {NAME_KEY: name, PRICE_KEY: price, QUANTITY_KEY: quantity}
#             created_id = create_product(storage, product_names, fields)
#             print_result(created_id)
#             return True

#         case "read" if len(parts) == 2:
#             product_id = parts[1]
#             result_read = read_product(storage, product_id)
#             print_result(result_read)
#             return True

#         case "delete" if len(parts) == 2:
#             product_id = parts[1]
#             result_delete = delete_product(storage, product_names, product_id)
#             print_result(result_delete)
#             return True

#         case "update" if len(parts) >= 5:
#             product_id = parts[1]
#             name = " ".join(parts[2:-2])
#             price = Decimal(parts[-2])
#             quantity = int(parts[-1])
#             fields = {NAME_KEY: name, PRICE_KEY: price, QUANTITY_KEY: quantity}
#             updated_prod = update_product(storage, product_names, product_id, fields)
#             print_result(updated_prod)
#             return True

#         case _:
#             print(f"'{line}' is not a command")
#             return True


# def main() -> None:
#     """Run the admin console until the ``exit`` command is entered.

#     A single product store, and the set of normalised names it holds, are
#     created empty and kept in memory for the whole session. Each iteration
#     reads one line from stdin, strips its surrounding whitespace and hands
#     it to :func:`run_command`. A line that names a command but whose price
#     or quantity argument does not parse is caught here and reported
#     without stopping the loop; only ``exit`` ends it.
#     """
#     storage: dict[str, Product] = {}
#     product_names: set[str] = set()
#     running = True

#     while running:
#         line = input(PROMPT).strip()

#         try:
#             running = run_command(storage, product_names, line)

#         except (ValueError, InvalidOperation):
#             print(f"{line!r} names a command but its arguments are invalid")


# if __name__ == "__main__":
#     main()

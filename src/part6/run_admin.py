from decimal import Decimal, InvalidOperation
from typing import Final

from .constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from .crud import ProductCrud
from .enumerations import Command
from .models.product import NAME_KEY, PRICE_KEY, QUANTITY_KEY
from .table_render import TableRenderStr


PROMPT: Final[str] = "admin> "
HELP_TEXT: Final[str] = (
    "Available commands:\n"
    "  help                                       show this message\n"
    "  exit                                       leave the console\n"
    "  show                                       print the whole store as a table\n"
    "  create <name...> <price> <quantity>        add a product, print its new id\n"
    "  read <id>                                  print the product with that id\n"
    "  update <id> <name...> <price> <quantity>   overwrite that product's fields\n"
    "  delete <id>                                remove the product with that id\n"
    "  stats                                      print call statistics of the CRUD commands\n"
    "\n"
    "For create and update the price and quantity are the last two words of the\n"
    "line; everything before them is the product name, so it may contain spaces\n"
    '(for example "Gibson SG Junior") and needs no quoting.'
)


def run_command(product_crud: ProductCrud, line: str) -> bool:
    words = line.split()

    if not words:
        print(f"{line!r} is not a command")
        return True

    command = words[0]

    match words:
        case ["help"]:
            print(HELP_TEXT)
            return True
        case ["exit"]:
            return False
        case ["show"]:
            print(
                TableRenderStr.render_table(
                    product_crud.id_to_product,
                    TABLE_HEADERS_PRODUCT,
                )
            )
            return True
        case ["stats"]:
            print(
                TableRenderStr.render_table(
                    product_crud.command_name_to_stat,
                    TABLE_HEADERS_STATS,
                )
            )
            return True
        case ["read", product_id]:
            product = product_crud.read_product(int(product_id))
            print(product)
            return True
        case ["delete", product_id]:
            deleted_id = product_crud.delete_product(int(product_id))
            print(deleted_id)
            return True
        case ["update", product_id, *args] if len(args) >= 3:
            name = " ".join(args[:-2])
            price = Decimal(args[-2])
            quantity = int(args[-1])
            product = product_crud.update_product(
                int(product_id),
                {
                    NAME_KEY: name,
                    PRICE_KEY: price,
                    QUANTITY_KEY: quantity,
                },
            )
            print(product)
            return True
        case ["create", *args] if len(args) >= 3:
            name = " ".join(args[:-2])
            price = Decimal(args[-2])
            quantity = int(args[-1])
            new_id = product_crud.create_product(
                {
                    NAME_KEY: name,
                    PRICE_KEY: price,
                    QUANTITY_KEY: quantity,
                }
            )
            print(new_id)
            return True
        case _:
            if command in Command:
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
        except (ValueError, InvalidOperation):
            print(f"{line!r} names a command but its arguments are invalid")


if __name__ == "__main__":
    main()

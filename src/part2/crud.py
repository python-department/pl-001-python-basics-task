"""Create/read/update/delete operations over the in-memory product store.

Every operation takes the store -- a list of
:data:`~src.part2.storage.Product` tuples -- as its first argument and
works on it in place. The failure path never raises: the operation prints
an explanatory message to stdout and returns ``None``.

The identifier of a new product is derived from the store itself
(:func:`generate_product_id`): one past the greatest identifier in use, or
:data:`~src.part2.storage.PRODUCT_ID_MIN` when the store is empty.
Product names are kept unique -- :func:`create_product` refuses a name that
is already taken.
"""

from decimal import Decimal

from .storage import (
    NAME_INDEX,
    PRODUCT_ID_INDEX,
    PRODUCT_ID_MIN,
    Product,
)
from .utils import normalize_price  # noqa: F401


def generate_product_id(storage: list[Product]) -> int:
    """Choose the identifier for the next product added to ``storage``.

    Args:
        storage: The product store to inspect.

    Returns:
        One past the greatest identifier currently held in ``storage``, or
        :data:`~src.part2.storage.PRODUCT_ID_MIN` when ``storage`` is
        empty.
    """
    # TODO: реализуйте функцию
    return 0


def create_product(
    storage: list[Product], fields: tuple[str, Decimal, int]
) -> int | None:
    product_name = fields[0]
    storage_product_names = [product[NAME_INDEX] for product in storage]
    if product_name in storage_product_names:
        print(f"product name '{product_name}' is already taken")
        return None

    product_id = generate_product_id(storage)
    product_price = normalize_price(fields[1])
    product_quantity = fields[2]
    storage.append((product_id, product_name, product_price, product_quantity))
    return product_id


def read_product(storage: list[Product], product_id: int) -> Product | None:
    """Return the product stored under ``product_id``.

    Args:
        storage: The product store to search.
        product_id: The identifier to look up.

    Returns:
        The matching ``(product_id, name, price, quantity)`` record, or
        ``None`` when no product carries that identifier (a message is
        printed in that case).
    """
    # TODO: реализуйте функцию
    return (0, "", Decimal(0), 0)


def update_product(
    storage: list[Product],
    product_id: int,
    fields: tuple[str, Decimal, int],
) -> Product | None:
    for i, product in enumerate(storage):
        if product[PRODUCT_ID_INDEX] == product_id:
            updated_product = (
                product_id,
                fields[0],
                normalize_price(fields[1]),
                fields[2],
            )
            storage[i] = updated_product
            return updated_product
    print(f"no product with id {product_id}")
    return None


def delete_product(storage: list[Product], product_id: int) -> int | None:
    for product in storage:
        if product[PRODUCT_ID_INDEX] == product_id:
            storage.remove(product)
            return product_id
    print(f"no product with id {product_id}")
    return None

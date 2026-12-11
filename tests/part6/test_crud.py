from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from itertools import count
from typing import Any

import pytest
from src.part6.crud import ProductCrud
from src.part6.decorators import Registry
from src.part6.enumerations import Command
from src.part6.models.product import Product
from src.part6.snowflake.constants import NODE_ID_DEFAULT
from src.part6.snowflake.snowflake_id import decode_node_id


def make_crud(ids: Iterator[int] | None = None) -> tuple[ProductCrud, list[int]]:
    """A store with a deterministic id generator, plus the issued ids."""
    ids = count(1) if ids is None else ids
    generated: list[int] = []

    def generator() -> int:
        product_id = next(ids)
        generated.append(product_id)
        return product_id

    return ProductCrud(id_generator=generator), generated


def make_product(
    crud: ProductCrud, name: str = "saw", price: str = "1.00", quantity: int = 3
) -> int:
    return crud.create_product(
        {
            "name": name,
            "price": Decimal(price),
            "quantity": quantity,
        }
    )


def stats_of(crud: ProductCrud) -> Registry:
    return crud.command_name_to_stat


def deltas(before: Registry, after: Registry) -> dict[Command, tuple[int, int]]:
    return {
        key: (
            after[key].amount_success - before[key].amount_success,
            after[key].amount_fail - before[key].amount_fail,
        )
        for key in before
    }


def test_registry_has_exactly_four_records_in_command_order() -> None:
    crud, _ = make_crud()

    registry = stats_of(crud)

    assert list(registry) == [
        Command.CREATE,
        Command.READ,
        Command.UPDATE,
        Command.DELETE,
    ]
    assert all(
        isinstance(stat, type(registry[Command.CREATE])) for stat in registry.values()
    )


def test_default_id_generator_is_a_snowflake_generator() -> None:
    crud = ProductCrud()

    product_id = make_product(crud)

    assert 0 < product_id < 2**63
    assert decode_node_id(product_id) == NODE_ID_DEFAULT


def test_create_product_stores_a_normalised_product_and_returns_the_id() -> None:
    crud, generated = make_crud()

    product_id = crud.create_product(
        {"name": "  Saw  ", "price": Decimal("1.005"), "quantity": 3}
    )

    assert product_id == 1
    assert generated == [1]
    product = crud.read_product(product_id)
    assert (product.name, product.price, product.quantity) == (
        "saw",
        Decimal("1.01"),
        3,
    )


def test_create_product_keeps_the_insertion_order() -> None:
    crud, _ = make_crud()

    first = make_product(crud, "a")
    second = make_product(crud, "b")
    crud.update_product(second, {"name": "c"})

    assert list(crud.id_to_product) == [first, second]


def test_create_product_does_not_modify_the_fields_dict() -> None:
    crud, _ = make_crud()
    fields: dict[str, Any] = {
        "name": "saw",
        "price": Decimal("1.00"),
        "quantity": 3,
    }
    snapshot = dict(fields)

    crud.create_product(fields)

    assert fields == snapshot


def test_create_product_rejects_a_duplicate_name() -> None:
    crud, generated = make_crud()
    make_product(crud)

    with pytest.raises(KeyError, match=r"product name 'saw' is already taken"):
        make_product(crud, "  SAW ")

    # The id generator is not called on a refusal.
    assert generated == [1]
    assert len(crud.id_to_product) == 1


def test_create_product_rejects_an_invalid_value() -> None:
    crud, generated = make_crud()

    with pytest.raises(ValueError):
        make_product(crud, price="0.001")

    assert generated == []
    assert crud.id_to_product == {}


def test_create_product_rejects_missing_keys() -> None:
    crud, generated = make_crud()

    with pytest.raises(KeyError):
        crud.create_product({"name": "saw", "price": Decimal("1.00")})

    assert generated == []


def test_create_product_lets_generator_errors_reach_the_caller() -> None:
    def broken_generator() -> int:
        raise RuntimeError("boom")

    crud = ProductCrud(id_generator=broken_generator)

    with pytest.raises(RuntimeError, match="boom"):
        make_product(crud)

    assert crud.id_to_product == {}


def test_read_product_returns_the_stored_object_itself() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    assert crud.read_product(product_id) is crud.read_product(product_id)


def test_read_product_rejects_an_unknown_id() -> None:
    crud, _ = make_crud()

    with pytest.raises(KeyError, match=r"no product with id 42"):
        crud.read_product(42)


def test_update_product_replaces_only_the_given_fields() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    updated = crud.update_product(product_id, {"price": Decimal("2.00")})

    assert (updated.name, updated.price, updated.quantity) == (
        "saw",
        Decimal("2.00"),
        3,
    )


def test_update_product_keeps_a_zero_quantity() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud, quantity=0)

    crud.update_product(product_id, {"quantity": 0})

    assert crud.read_product(product_id).quantity == 0


def test_update_product_replaces_the_object() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)
    old_product = crud.read_product(product_id)

    crud.update_product(product_id, {"name": "new"})

    new_product = crud.read_product(product_id)
    assert new_product is not old_product
    assert old_product.name == "saw"
    assert new_product.name == "new"


def test_update_product_allows_renaming_to_its_own_name() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    updated = crud.update_product(product_id, {"name": " SAW "})

    assert updated.name == "saw"


def test_update_product_rejects_a_name_taken_by_another_product() -> None:
    crud, _ = make_crud()
    first_id = make_product(crud, "a")
    second_id = make_product(crud, "b")

    with pytest.raises(KeyError, match=r"product name 'a' is already taken"):
        crud.update_product(second_id, {"name": "A"})

    # Neither product changed its name.
    assert crud.read_product(first_id).name == "a"
    assert crud.read_product(second_id).name == "b"


def test_update_product_rejects_an_invalid_value_and_changes_nothing() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    with pytest.raises(ValueError):
        crud.update_product(product_id, {"name": "new", "price": Decimal(-1)})

    product = crud.read_product(product_id)
    assert product.name == "saw"
    assert product.price == Decimal("1.00")


def test_update_product_frees_the_old_name_and_takes_the_new_one() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud, "old")

    crud.update_product(product_id, {"name": "new"})

    # The old name can be reused, the new one is taken.
    make_product(crud, "old")
    with pytest.raises(KeyError):
        make_product(crud, "new")


def test_update_product_rejects_an_unknown_id() -> None:
    crud, _ = make_crud()

    with pytest.raises(KeyError, match=r"no product with id 42"):
        crud.update_product(42, {"name": "x"})


def test_update_product_does_not_modify_the_fields_dict() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)
    fields: dict[str, Any] = {"name": "new"}
    snapshot = dict(fields)

    crud.update_product(product_id, fields)

    assert fields == snapshot


def test_delete_product_removes_the_product_and_frees_its_name() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    assert crud.delete_product(product_id) == product_id
    assert crud.id_to_product == {}

    # The freed name can be used again.
    make_product(crud)


def test_delete_product_keeps_the_order_of_the_rest() -> None:
    crud, _ = make_crud()
    first = make_product(crud, "a")
    second = make_product(crud, "b")
    make_product(crud, "c")

    crud.delete_product(second)

    assert list(crud.id_to_product) == [first, 3]


def test_delete_product_rejects_an_unknown_id() -> None:
    crud, _ = make_crud()

    with pytest.raises(KeyError, match=r"no product with id 42"):
        crud.delete_product(42)


def test_id_to_product_is_a_detached_deep_copy() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    snapshot = crud.id_to_product
    snapshot[product_id].name = "changed"
    snapshot[999] = Product("ghost", Decimal("1.00"), 1)

    # The store is unaffected by changes to the snapshot.
    assert crud.read_product(product_id).name == "saw"
    assert 999 not in crud.id_to_product

    # Later store operations do not change the earlier snapshot.
    crud.delete_product(product_id)
    assert product_id in snapshot


def test_command_name_to_stat_is_a_detached_deep_copy() -> None:
    crud, _ = make_crud()

    snapshot = stats_of(crud)
    snapshot[Command.CREATE].amount_success = 100500

    assert stats_of(crud)[Command.CREATE].amount_success != 100500


def test_property_access_is_not_counted() -> None:
    crud, _ = make_crud()
    before = stats_of(crud)

    _ = crud.id_to_product
    _ = crud.command_name_to_stat

    assert deltas(before, stats_of(crud)) == {key: (0, 0) for key in before}


def test_create_success_is_counted() -> None:
    crud, _ = make_crud()
    before = stats_of(crud)

    make_product(crud)

    change = deltas(before, stats_of(crud))
    assert change[Command.CREATE] == (1, 0)
    assert change[Command.READ] == (0, 0)
    assert change[Command.UPDATE] == (0, 0)
    assert change[Command.DELETE] == (0, 0)


def test_failed_operations_are_counted_under_their_own_command() -> None:
    crud, _ = make_crud()
    make_product(crud)
    before = stats_of(crud)

    with pytest.raises(KeyError):
        crud.read_product(42)
    with pytest.raises(KeyError):
        crud.update_product(42, {"name": "x"})
    with pytest.raises(KeyError):
        crud.delete_product(42)
    with pytest.raises(KeyError):
        make_product(crud)  # duplicate name

    change = deltas(before, stats_of(crud))
    assert change[Command.CREATE] == (0, 1)
    assert change[Command.READ] == (0, 1)
    assert change[Command.UPDATE] == (0, 1)
    assert change[Command.DELETE] == (0, 1)


def test_update_and_delete_do_not_touch_the_read_counter() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)
    before = stats_of(crud)

    crud.read_product(product_id)
    crud.update_product(product_id, {"quantity": 5})
    crud.delete_product(product_id)

    change = deltas(before, stats_of(crud))
    assert change[Command.CREATE] == (0, 0)
    assert change[Command.READ] == (1, 0)
    assert change[Command.UPDATE] == (1, 0)
    assert change[Command.DELETE] == (1, 0)


def test_unexpected_exceptions_are_not_counted() -> None:
    crud, _ = make_crud()
    before = stats_of(crud)

    with pytest.raises(InvalidOperation):
        crud.create_product({"name": "x", "price": Decimal("1e30"), "quantity": 1})

    assert deltas(before, stats_of(crud)) == {key: (0, 0) for key in before}


def test_statistics_are_shared_by_every_instance() -> None:
    first_crud, _ = make_crud()
    second_crud = ProductCrud(id_generator=count(100))
    before = stats_of(first_crud)

    make_product(first_crud)

    # Both snapshots show the same counters, whatever instance ran the call.
    def counts(crud: ProductCrud) -> dict[Command, tuple[int, int]]:
        return {
            key: (stat.amount_success, stat.amount_fail)
            for key, stat in stats_of(crud).items()
        }

    assert counts(first_crud) == counts(second_crud)
    change = deltas(before, stats_of(second_crud))
    assert change[Command.CREATE] == (1, 0)

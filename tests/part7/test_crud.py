from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from itertools import count

import pytest
from src.part7.crud import ProductCrud
from src.part7.decorators import Registry
from src.part7.enumerations import Command
from src.part7.models.product import Product
from src.part7.snowflake.constants import NODE_ID_DEFAULT
from src.part7.snowflake.snowflake_id import decode_node_id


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
        {"name": name, "price": Decimal(price), "quantity": quantity}
    )


def stats_of(crud: ProductCrud) -> Registry:
    return crud.command_name_to_stat


def stat_counts(crud: ProductCrud) -> dict[str, tuple[int, int]]:
    return {
        str(key): (stat.amount_success, stat.amount_fail)
        for key, stat in stats_of(crud).items()
    }


def deltas(before: Registry, after: Registry) -> dict[Command, tuple[int, int]]:
    return {
        key: (
            after[key].amount_success - before[key].amount_success,
            after[key].amount_fail - before[key].amount_fail,
        )
        for key in before
    }


# --- Идентификаторы и статистика ------------------------------------------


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


# --- Итерация по хранилищу ------------------------------------------------


def test_iteration_yields_id_product_pairs_in_insertion_order() -> None:
    crud, _ = make_crud()
    first = make_product(crud, "a")
    second = make_product(crud, "b")

    assert list(crud) == [
        (first, crud.read_product(first)),
        (second, crud.read_product(second)),
    ]
    assert [pair[0] for pair in crud] == [first, second]
    assert [pair[1].name for pair in crud] == ["a", "b"]


def test_iteration_keeps_the_place_of_an_updated_product() -> None:
    crud, _ = make_crud()
    first = make_product(crud, "a")
    second = make_product(crud, "b")

    crud.update_product(second, {"name": "c"})

    assert [product_id for product_id, _ in crud] == [first, second]


def test_a_new_iteration_starts_from_the_beginning_and_sees_current_data() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    first_pass = list(crud)
    assert len(first_pass) == 1

    crud.delete_product(product_id)
    assert list(crud) == []

    make_product(crud, "new")
    assert [product_id for product_id, _ in crud] == [2]


def test_iteration_yields_the_stored_objects_without_copying() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    ((_, iterated_product),) = crud

    assert iterated_product is crud.read_product(product_id)


def test_iteration_is_not_counted_in_the_statistics() -> None:
    crud, _ = make_crud()
    make_product(crud)
    before = stats_of(crud)

    list(crud)
    for _, product in crud:
        assert product is not None

    assert deltas(before, stats_of(crud)) == {key: (0, 0) for key in before}


# --- len ------------------------------------------------------------------


def test_len_counts_the_stored_products() -> None:
    crud, _ = make_crud()

    assert len(crud) == 0

    make_product(crud)
    make_product(crud, "b")
    assert len(crud) == 2

    crud.delete_product(1)
    assert len(crud) == 1


def test_an_empty_store_is_false_in_a_boolean_context() -> None:
    crud, _ = make_crud()

    assert not crud
    assert bool(crud) is False

    make_product(crud)
    assert bool(crud) is True


def test_len_is_not_counted_in_the_statistics() -> None:
    crud, _ = make_crud()
    make_product(crud)
    before = stats_of(crud)

    _ = len(crud)

    assert deltas(before, stats_of(crud)) == {key: (0, 0) for key in before}


# --- from_pairs -----------------------------------------------------------


def test_from_pairs_builds_a_store_with_the_given_ids() -> None:
    pairs = [
        (7, Product("cordless drill", Decimal("89.90"), 12)),
        (3, Product("claw hammer", Decimal("9.90"), 40)),
    ]

    crud = ProductCrud.from_pairs(pairs)

    assert len(crud) == 2
    assert [product_id for product_id, _ in crud] == [7, 3]
    assert str(crud.read_product(3)) == "name: claw hammer, price: 9.90, quantity: 40"
    assert crud.read_product(7).name == "cordless drill"


def test_from_pairs_of_an_empty_iterable_gives_an_empty_store() -> None:
    crud = ProductCrud.from_pairs([])

    assert len(crud) == 0
    assert list(crud) == []


def test_from_pairs_accepts_a_one_shot_iterator() -> None:
    def pairs() -> Iterator[tuple[int, Product]]:
        yield 1, Product("a", Decimal("1.00"), 1)
        yield 2, Product("b", Decimal("2.00"), 2)

    crud = ProductCrud.from_pairs(pairs())

    assert [product_id for product_id, _ in crud] == [1, 2]


def test_from_pairs_stores_the_objects_as_passed() -> None:
    product = Product("a", Decimal("1.00"), 1)

    crud = ProductCrud.from_pairs([(5, product)])

    assert crud.read_product(5) is product


def test_from_pairs_takes_the_names_as_taken() -> None:
    crud = ProductCrud.from_pairs([(1, Product("cordless drill", Decimal("1.00"), 1))])

    with pytest.raises(
        KeyError, match=r"product name 'cordless drill' is already taken"
    ):
        make_product(crud, "  CORDLESS DRILL ")

    with pytest.raises(KeyError, match=r"no product with id 2"):
        crud.read_product(2)


def test_from_pairs_rejects_a_repeated_id() -> None:
    pairs = [
        (7, Product("a", Decimal("1.00"), 1)),
        (7, Product("b", Decimal("2.00"), 2)),
    ]

    with pytest.raises(KeyError, match=r"product id 7 is already taken"):
        ProductCrud.from_pairs(pairs)


def test_from_pairs_rejects_a_repeated_name() -> None:
    product = Product("cordless drill", Decimal("1.00"), 1)

    with pytest.raises(
        KeyError, match=r"product name 'cordless drill' is already taken"
    ):
        ProductCrud.from_pairs([(1, product), (2, product)])


def test_from_pairs_does_not_call_the_default_id_generator() -> None:
    crud = ProductCrud.from_pairs([(1, Product("a", Decimal("1.00"), 1))])

    # The identifiers issued later come from a default snowflake generator.
    new_id = make_product(crud, "b")
    assert decode_node_id(new_id) == NODE_ID_DEFAULT
    assert new_id not in (1,)


def test_from_pairs_does_not_change_the_statistics() -> None:
    before = stat_counts(ProductCrud.from_pairs([]))

    ProductCrud.from_pairs([(1, Product("a", Decimal("1.00"), 1))])

    assert stat_counts(ProductCrud.from_pairs([])) == before


# --- CRUD-операции --------------------------------------------------------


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


def test_create_product_does_not_modify_the_fields_dict() -> None:
    crud, _ = make_crud()
    fields: dict[str, object] = {"name": "saw", "price": Decimal("1.00"), "quantity": 3}
    snapshot = dict(fields)

    crud.create_product(fields)

    assert fields == snapshot


def test_create_product_rejects_a_duplicate_name() -> None:
    crud, generated = make_crud()
    make_product(crud)

    with pytest.raises(KeyError, match=r"product name 'saw' is already taken"):
        make_product(crud, "  SAW ")

    assert generated == [1]
    assert len(crud) == 1


def test_create_product_rejects_an_invalid_value() -> None:
    crud, generated = make_crud()

    with pytest.raises(ValueError):
        make_product(crud, price="0.001")

    assert generated == []
    assert len(crud) == 0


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

    assert len(crud) == 0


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

    assert crud.update_product(product_id, {"name": " SAW "}).name == "saw"


def test_update_product_rejects_a_name_taken_by_another_product() -> None:
    crud, _ = make_crud()
    first_id = make_product(crud, "a")
    second_id = make_product(crud, "b")

    with pytest.raises(KeyError, match=r"product name 'a' is already taken"):
        crud.update_product(second_id, {"name": "A"})

    assert crud.read_product(first_id).name == "a"
    assert crud.read_product(second_id).name == "b"


def test_update_product_changes_nothing_on_an_invalid_value() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    with pytest.raises(ValueError):
        crud.update_product(product_id, {"name": "new", "price": Decimal(-1)})

    product = crud.read_product(product_id)
    assert (product.name, product.price) == ("saw", Decimal("1.00"))


def test_update_product_frees_the_old_name_and_takes_the_new_one() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud, "old")

    crud.update_product(product_id, {"name": "new"})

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
    fields: dict[str, object] = {"name": "new"}
    snapshot = dict(fields)

    crud.update_product(product_id, fields)

    assert fields == snapshot


def test_delete_product_removes_the_product_and_frees_its_name() -> None:
    crud, _ = make_crud()
    product_id = make_product(crud)

    assert crud.delete_product(product_id) == product_id
    assert len(crud) == 0

    make_product(crud)


def test_delete_product_keeps_the_order_of_the_rest() -> None:
    crud, _ = make_crud()
    first = make_product(crud, "a")
    second = make_product(crud, "b")
    make_product(crud, "c")

    crud.delete_product(second)

    assert [product_id for product_id, _ in crud] == [first, 3]


def test_delete_product_rejects_an_unknown_id() -> None:
    crud, _ = make_crud()

    with pytest.raises(KeyError, match=r"no product with id 42"):
        crud.delete_product(42)


# --- Свойства и статистика вызовов ----------------------------------------


def test_id_to_product_is_gone() -> None:
    crud, _ = make_crud()

    assert not hasattr(crud, "id_to_product")


def test_command_name_to_stat_is_a_detached_deep_copy() -> None:
    crud, _ = make_crud()

    snapshot = stats_of(crud)
    snapshot[Command.CREATE].amount_success = 100500

    assert stats_of(crud)[Command.CREATE].amount_success != 100500


def test_property_access_is_not_counted() -> None:
    crud, _ = make_crud()
    make_product(crud)
    before = stats_of(crud)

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

    def counts(crud: ProductCrud) -> dict[Command, tuple[int, int]]:
        return {
            key: (stat.amount_success, stat.amount_fail)
            for key, stat in stats_of(crud).items()
        }

    assert counts(first_crud) == counts(second_crud)
    assert deltas(before, stats_of(second_crud))[Command.CREATE] == (1, 0)

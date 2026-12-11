import json
from decimal import Decimal, InvalidOperation
from itertools import islice
from pathlib import Path

import pytest
from src.part7.crud import ProductCrud
from src.part7.models.product import Product
from src.part7.storage import FileStorage


def make_product(name: str = "saw", price: str = "1.00", quantity: int = 3) -> Product:
    return Product(name, Decimal(price), quantity)


def make_pairs() -> list[tuple[int, Product]]:
    return [
        (7, make_product("cordless drill", "89.90", 12)),
        (3, make_product("claw hammer", "9.90", 40)),
    ]


# --- __init__ -------------------------------------------------------------


def test_init_neither_reads_nor_creates_the_file(tmp_path: Path) -> None:
    path = tmp_path / "store.json"

    storage = FileStorage(path)

    assert not path.exists()
    assert storage.path == path


def test_init_accepts_a_string_path(tmp_path: Path) -> None:
    path = tmp_path / "store.json"

    assert FileStorage(str(path)).path == str(path)


# --- load -----------------------------------------------------------------


def test_load_reads_the_documented_format(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text(
        json.dumps(
            {
                "1": {"name": "cordless drill", "price": "89.90", "quantity": 12},
                "2": {"name": "claw hammer", "price": "9.90", "quantity": 40},
            }
        )
    )

    loaded = list(FileStorage(path).load())

    assert [product_id for product_id, _ in loaded] == [1, 2]
    assert str(loaded[0][1]) == "name: cordless drill, price: 89.90, quantity: 12"
    assert loaded[0][1].price == Decimal("89.90")
    assert isinstance(loaded[0][1].price, Decimal)


def test_load_turns_the_string_ids_back_into_ints(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text('{"42": {"name": "saw", "price": "1.00", "quantity": 3}}')

    ((product_id, _),) = FileStorage(path).load()

    assert product_id == 42
    assert isinstance(product_id, int)


def test_load_is_lazy_about_reading_the_file(tmp_path: Path) -> None:
    path = tmp_path / "store.json"

    generator = FileStorage(path).load()
    assert not path.exists()

    path.write_text('{"1": {"name": "saw", "price": "1.00", "quantity": 3}}')

    assert [product_id for product_id, _ in generator] == [1]


def test_load_builds_the_products_one_at_a_time(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text(
        json.dumps(
            {
                "1": {"name": "saw", "price": "1.00", "quantity": 3},
                "2": {"name": None, "price": "1.00", "quantity": 3},
            }
        )
    )

    # The broken second product is never reached, so its error never happens.
    first = next(islice(FileStorage(path).load(), 1))

    assert first[0] == 1


def test_load_of_a_missing_file_gives_nothing_and_creates_no_file(
    tmp_path: Path,
) -> None:
    path = tmp_path / "missing" / "store.json"

    assert list(FileStorage(path).load()) == []
    assert not path.exists()


def test_load_of_an_empty_file_gives_nothing(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text("")

    assert list(FileStorage(path).load()) == []


def test_load_of_a_whitespace_only_file_gives_nothing(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text("  \n\t \n")

    assert list(FileStorage(path).load()) == []


def test_load_of_an_empty_json_object_gives_nothing(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text("{}")

    assert list(FileStorage(path).load()) == []


def test_load_raises_the_errors_while_iterating(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text("not json at all")
    storage = FileStorage(path)

    generator = storage.load()

    # Calling load() itself raises nothing.
    with pytest.raises(json.JSONDecodeError):
        next(generator)


def test_load_of_an_unreadable_file_raises_oserror(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.mkdir()

    with pytest.raises(OSError):
        list(FileStorage(path).load())


def test_load_requires_every_field_of_a_product(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text('{"1": {"name": "saw", "quantity": 3}}')

    with pytest.raises(KeyError):
        list(FileStorage(path).load())


def test_load_rejects_an_id_that_is_not_an_integer(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text('{"one": {"name": "saw", "price": "1.00", "quantity": 3}}')

    with pytest.raises(ValueError):
        list(FileStorage(path).load())


def test_load_rejects_a_value_the_model_refuses(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text('{"1": {"name": "saw", "price": "1.00", "quantity": -3}}')

    with pytest.raises(ValueError):
        list(FileStorage(path).load())


def test_load_rejects_a_price_that_is_not_a_number(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    path.write_text('{"1": {"name": "saw", "price": "free", "quantity": 3}}')

    with pytest.raises(InvalidOperation):
        list(FileStorage(path).load())


# --- save -----------------------------------------------------------------


def test_save_writes_the_documented_format(tmp_path: Path) -> None:
    path = tmp_path / "store.json"

    FileStorage(path).save([(1, make_product("cordless drill", "89.9", 12))])

    assert path.read_text() == (
        "{\n"
        '    "1": {\n'
        '        "name": "cordless drill",\n'
        '        "price": "89.90",\n'
        '        "quantity": 12\n'
        "    }\n"
        "}"
    )


def test_save_writes_the_ids_as_strings_and_the_price_with_two_digits(
    tmp_path: Path,
) -> None:
    path = tmp_path / "store.json"

    FileStorage(path).save(make_pairs())

    saved = json.loads(path.read_text())
    assert list(saved) == ["7", "3"]
    assert saved["7"] == {"name": "cordless drill", "price": "89.90", "quantity": 12}


def test_save_of_an_empty_set_writes_an_empty_object(tmp_path: Path) -> None:
    path = tmp_path / "store.json"

    FileStorage(path).save([])

    assert json.loads(path.read_text()) == {}


def test_save_replaces_the_previous_contents(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    storage = FileStorage(path)
    storage.save(make_pairs())

    storage.save([(1, make_product("only"))])

    assert list(json.loads(path.read_text())) == ["1"]


def test_save_keeps_the_last_product_of_a_repeated_id(tmp_path: Path) -> None:
    path = tmp_path / "store.json"

    FileStorage(path).save(
        [
            (1, make_product("first")),
            (1, make_product("second")),
        ]
    )

    assert json.loads(path.read_text())["1"]["name"] == "second"


def test_save_creates_the_missing_directories(tmp_path: Path) -> None:
    path = tmp_path / "deep" / "nested" / "store.json"

    FileStorage(path).save(make_pairs())

    assert json.loads(path.read_text())["7"]["name"] == "cordless drill"


def test_save_accepts_any_iterable_of_pairs(tmp_path: Path) -> None:
    path = tmp_path / "store.json"

    FileStorage(path).save(iter(make_pairs()))

    assert list(json.loads(path.read_text())) == ["7", "3"]


def test_save_of_a_failing_iterable_leaves_the_file_untouched(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    storage = FileStorage(path)
    storage.save(make_pairs())
    before = path.read_text()

    def broken() -> "object":
        yield (1, make_product("new"))
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        storage.save(broken())

    assert path.read_text() == before


def test_save_of_a_failing_iterable_does_not_create_the_file(tmp_path: Path) -> None:
    path = tmp_path / "new" / "store.json"

    def broken() -> "object":
        yield (1, make_product("new"))
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        FileStorage(path).save(broken())

    assert not path.exists()


def test_save_raises_oserror_when_the_file_cannot_be_written(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("not a directory")

    with pytest.raises(OSError):
        FileStorage(blocker / "store.json").save(make_pairs())


# --- autosave -------------------------------------------------------------


def test_autosave_yields_none_and_saves_on_leaving_the_block(
    tmp_path: Path,
) -> None:
    path = tmp_path / "store.json"
    storage = FileStorage(path)

    with storage.autosave(make_pairs()) as value:
        assert value is None

    assert list(json.loads(path.read_text())) == ["7", "3"]


def test_autosave_saves_what_is_in_the_pairs_on_leaving_the_block(
    tmp_path: Path,
) -> None:
    path = tmp_path / "store.json"
    storage = FileStorage(path)
    crud = ProductCrud.from_pairs([])

    with storage.autosave(crud):
        crud.create_product({"name": "saw", "price": Decimal("1.00"), "quantity": 3})
        crud.create_product({"name": "hammer", "price": Decimal("2.00"), "quantity": 1})

    saved = json.loads(path.read_text())
    assert [product["name"] for product in saved.values()] == ["saw", "hammer"]


def test_autosave_saves_when_the_block_raises(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    storage = FileStorage(path)
    crud = ProductCrud.from_pairs([])

    with pytest.raises(ZeroDivisionError), storage.autosave(crud):
        crud.create_product({"name": "saw", "price": Decimal("1.00"), "quantity": 3})
        raise ZeroDivisionError("boom")

    assert len(json.loads(path.read_text())) == 1


def test_autosave_does_not_touch_the_file_before_the_block_ends(
    tmp_path: Path,
) -> None:
    path = tmp_path / "store.json"

    with pytest.raises(ZeroDivisionError), FileStorage(path).autosave([]):
        raise ZeroDivisionError("boom")

    assert json.loads(path.read_text()) == {}


def test_autosave_lets_the_error_of_saving_reach_the_caller(
    tmp_path: Path,
) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("not a directory")

    with pytest.raises(OSError), FileStorage(blocker / "store.json").autosave([]):
        pass


def test_saved_file_loads_back_into_an_equal_store(tmp_path: Path) -> None:
    path = tmp_path / "store.json"
    storage = FileStorage(path)
    pairs = make_pairs()

    storage.save(pairs)

    restored = ProductCrud.from_pairs(storage.load())
    assert [product_id for product_id, _ in restored] == [7, 3]
    assert str(restored.read_product(3)) == str(dict(pairs)[3])

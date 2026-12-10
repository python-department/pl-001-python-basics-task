from __future__ import annotations

import json
from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pytest

from part7 import crud as crud_module
from part7 import run_admin as admin
from part7.enumerations import Command
from part7.models.product import (
    NAME_KEY,
    PRICE_KEY,
    QUANTITY_KEY,
    Product,
)
from part7.storage import FileStorage
from part7.table_render import TableRenderStr


ID_1 = 1_288_834_974_657_000_001
ID_2 = ID_1 + 1
ID_3 = ID_1 + 2

CRUD_COMMANDS = (
    Command.CREATE,
    Command.READ,
    Command.UPDATE,
    Command.DELETE,
)


def fields(
    name: str = "hammer",
    price: Decimal = Decimal(10),
    quantity: int = 10,
) -> dict[str, Any]:
    return {
        NAME_KEY: name,
        PRICE_KEY: price,
        QUANTITY_KEY: quantity,
    }


def make_crud(*ids: int) -> crud_module.ProductCrud:
    ids_iter: Iterator[int] = iter(ids)
    return crud_module.ProductCrud(id_generator=lambda: next(ids_iter))


def stats_snapshot(
    store: crud_module.ProductCrud,
) -> dict[Command, tuple[int, int]]:
    return {
        command: (
            store.command_name_to_stat[command].amount_success,
            store.command_name_to_stat[command].amount_fail,
        )
        for command in CRUD_COMMANDS
    }


class TestProductSerialization:
    def test_from_dict_with_json_price_and_extra_fields(self) -> None:
        data: dict[str, Any] = {
            "name": "  CORDLESS  DRILL ",
            "price": "89.90",
            "quantity": 12,
            "extra": "ignored",
        }
        original = data.copy()

        product = Product.from_dict(data, json=True)

        assert (product.name, product.price, product.quantity) == (
            "cordless drill",
            Decimal("89.90"),
            12,
        )
        assert data == original

    def test_from_dict_without_json_uses_decimal(self) -> None:
        data = fields(" Claw Hammer ", Decimal("9.999"), 5)

        product = Product.from_dict(data)

        assert (product.name, product.price, product.quantity) == (
            "claw hammer",
            Decimal("10.00"),
            5,
        )

    @pytest.mark.parametrize(
        "missing_key",
        [NAME_KEY, PRICE_KEY, QUANTITY_KEY],
    )
    def test_from_dict_rejects_missing_keys(self, missing_key: str) -> None:
        data = fields()
        del data[missing_key]

        with pytest.raises(KeyError) as error:
            Product.from_dict(data)

        assert error.value.args == (missing_key,)

    def test_from_dict_rejects_invalid_json_price(self) -> None:
        with pytest.raises(InvalidOperation):
            Product.from_dict(
                {
                    NAME_KEY: "hammer",
                    PRICE_KEY: "not-a-number",
                    QUANTITY_KEY: 5,
                },
                json=True,
            )

    @pytest.mark.parametrize(
        "data",
        [
            fields(" ", Decimal(10), 5),
            fields("hammer", Decimal(0), 5),
            fields("hammer", Decimal(10), -1),
        ],
    )
    def test_from_dict_uses_product_validation(
        self,
        data: dict[str, Any],
    ) -> None:
        with pytest.raises(ValueError):
            Product.from_dict(data)

    def test_to_dict_returns_new_dictionary(self) -> None:
        product = Product("Cordless Drill", Decimal("89.9"), 12)

        data = product.to_dict()

        assert data == {
            NAME_KEY: "cordless drill",
            PRICE_KEY: Decimal("89.90"),
            QUANTITY_KEY: 12,
        }
        assert data is not product.to_dict()

        data[NAME_KEY] = "changed"
        assert product.name == "cordless drill"

    def test_to_dict_json_price_is_string_with_two_decimal_places(self) -> None:
        product = Product("Cordless Drill", Decimal("89.9"), 12)

        assert product.to_dict(json=True) == {
            NAME_KEY: "cordless drill",
            PRICE_KEY: "89.90",
            QUANTITY_KEY: 12,
        }


class TestProductCrudIteration:
    def test_from_pairs_preserves_order_and_objects(self) -> None:
        first = Product("hammer", Decimal(10), 5)
        second = Product("saw", Decimal(20), 7)

        store = crud_module.ProductCrud.from_pairs(
            [(ID_1, first), (ID_2, second)]
        )

        expected = [(ID_1, first), (ID_2, second)]

        assert list(store) == expected
        assert list(store) == expected
        assert list(store)[0][1] is first
        assert list(store)[1][1] is second
        assert len(store) == 2

    def test_iteration_sees_new_products_and_restarts(self) -> None:
        store = crud_module.ProductCrud.from_pairs(
            [(ID_1, Product("hammer", Decimal(10), 5))]
        )

        first_iteration = list(store)
        assert len(first_iteration) == 1

        new_id = store.create_product(fields("saw"))
        second_iteration = list(store)

        assert len(second_iteration) == 2
        assert second_iteration[0] == first_iteration[0]
        assert second_iteration[1][0] == new_id
        assert len(list(store)) == 2

    def test_len_for_empty_and_nonempty_stores(self) -> None:
        empty = crud_module.ProductCrud.from_pairs(iter([]))
        assert len(empty) == 0

        store = crud_module.ProductCrud.from_pairs(
            [
                (ID_1, Product("hammer", Decimal(10), 5)),
                (ID_2, Product("saw", Decimal(20), 7)),
            ]
        )
        assert len(store) == 2

    def test_from_pairs_accepts_generator(self) -> None:
        products = (
            (product_id, Product(name, Decimal(10), 1))
            for product_id, name in ((ID_1, "hammer"), (ID_2, "saw"))
        )

        store = crud_module.ProductCrud.from_pairs(products)

        assert len(store) == 2
        assert [product.name for _, product in store] == ["hammer", "saw"]

    def test_from_pairs_rejects_duplicate_ids(self) -> None:
        first = Product("hammer", Decimal(10), 5)
        second = Product("saw", Decimal(20), 7)

        with pytest.raises(KeyError) as error:
            crud_module.ProductCrud.from_pairs(
                [(ID_1, first), (ID_1, second)]
            )

        assert error.value.args == (
            f"product id {ID_1} is already taken",
        )

    def test_from_pairs_rejects_duplicate_normalized_names(self) -> None:
        first = Product("Cordless Drill", Decimal(10), 5)
        second = Product(" CORDLESS   DRILL ", Decimal(20), 7)

        with pytest.raises(KeyError) as error:
            crud_module.ProductCrud.from_pairs(
                [(ID_1, first), (ID_2, second)]
            )

        assert error.value.args == (
            "product name 'cordless drill' is already taken",
        )


class TestFileStorage:
    def test_constructor_does_not_create_file(self, tmp_path: Path) -> None:
        path = tmp_path / "products.json"

        FileStorage(path)

        assert not path.exists()

    def test_load_returns_empty_for_missing_file(self, tmp_path: Path) -> None:
        path = tmp_path / "missing.json"
        storage = FileStorage(path)

        assert list(storage.load()) == []
        assert not path.exists()

    @pytest.mark.parametrize("contents", ["", " ", "\n\t  "])
    def test_load_returns_empty_for_empty_file(
        self,
        tmp_path: Path,
        contents: str,
    ) -> None:
        path = tmp_path / "products.json"
        path.write_text(contents, encoding="utf-8")

        assert list(FileStorage(path).load()) == []

    def test_load_is_lazy(self, tmp_path: Path) -> None:
        path = tmp_path / "products.json"
        path.write_text("{invalid json", encoding="utf-8")

        products = FileStorage(path).load()

        with pytest.raises(json.JSONDecodeError):
            next(products)

    def test_load_reads_products_in_file_order(self, tmp_path: Path) -> None:
        path = tmp_path / "products.json"
        path.write_text(
            json.dumps(
                {
                    str(ID_1): {
                        "name": "hammer",
                        "price": "10.00",
                        "quantity": 5,
                    },
                    str(ID_2): {
                        "name": "saw",
                        "price": "20.50",
                        "quantity": 7,
                    },
                }
            ),
            encoding="utf-8",
        )

        products = list(FileStorage(path).load())

        assert [product_id for product_id, _ in products] == [ID_1, ID_2]
        assert [
            (product.name, product.price, product.quantity)
            for _, product in products
        ] == [
            ("hammer", Decimal("10.00"), 5),
            ("saw", Decimal("20.50"), 7),
        ]

    @pytest.mark.parametrize(
        ("contents", "exception"),
        [
            ("{invalid json", json.JSONDecodeError),
            (
                '{"invalid-id": {"name": "hammer", '
                '"price": "10.00", "quantity": 5}}',
                ValueError,
            ),
            (
                '{"1": {"name": "hammer", "price": "10.00"}}',
                KeyError,
            ),
            (
                '{"1": {"name": " ", "price": "10.00", "quantity": 5}}',
                ValueError,
            ),
            (
                '{"1": {"name": "hammer", "price": "not-a-number", '
                '"quantity": 5}}',
                InvalidOperation,
            ),
            (
                '{"1": {"name": "hammer", "price": "10.00", '
                '"quantity": -1}}',
                ValueError,
            ),
        ],
    )
    def test_load_rejects_invalid_data(
        self,
        tmp_path: Path,
        contents: str,
        exception: type[Exception],
    ) -> None:
        path = tmp_path / "products.json"
        path.write_text(contents, encoding="utf-8")

        with pytest.raises(exception):
            list(FileStorage(path).load())

    def test_save_creates_directories_and_writes_json(self, tmp_path: Path) -> None:
        path = tmp_path / "nested" / "data" / "products.json"
        storage = FileStorage(path)

        products = [
            (ID_1, Product("Cordless Drill", Decimal("89.9"), 12)),
            (ID_2, Product("Claw Hammer", Decimal("9.9"), 40)),
        ]

        storage.save(products)

        assert json.loads(path.read_text(encoding="utf-8")) == {
            str(ID_1): {
                "name": "cordless drill",
                "price": "89.90",
                "quantity": 12,
            },
            str(ID_2): {
                "name": "claw hammer",
                "price": "9.90",
                "quantity": 40,
            },
        }

    def test_save_uses_last_product_for_duplicate_id(self, tmp_path: Path) -> None:
        path = tmp_path / "products.json"
        storage = FileStorage(path)

        storage.save(
            [
                (ID_1, Product("hammer", Decimal(10), 5)),
                (ID_1, Product("saw", Decimal(20), 7)),
            ]
        )

        assert list(storage.load()) == [
            (ID_1, Product("saw", Decimal(20), 7))
        ]

    def test_save_empty_iterable_writes_empty_object(self, tmp_path: Path) -> None:
        path = tmp_path / "products.json"

        FileStorage(path).save(iter([]))

        assert path.read_text(encoding="utf-8") == "{}"

    def test_save_does_not_overwrite_file_if_iteration_fails(
        self,
        tmp_path: Path,
    ) -> None:
        path = tmp_path / "products.json"
        path.write_text("original content", encoding="utf-8")
        storage = FileStorage(path)

        def broken_pairs() -> Iterator[tuple[int, Product]]:
            yield ID_1, Product("hammer", Decimal(10), 5)
            raise RuntimeError("iteration failed")

        with pytest.raises(RuntimeError, match="iteration failed"):
            storage.save(broken_pairs())

        assert path.read_text(encoding="utf-8") == "original content"

    def test_autosave_saves_state_at_context_exit(self, tmp_path: Path) -> None:
        path = tmp_path / "products.json"
        storage = FileStorage(path)

        products = [
            (ID_1, Product("hammer", Decimal(10), 5)),
        ]

        with storage.autosave(products) as result:
            assert result is None
            products.append(
                (ID_2, Product("saw", Decimal(20), 7))
            )

        assert [product_id for product_id, _ in storage.load()] == [
            ID_1,
            ID_2,
        ]

    def test_autosave_saves_even_if_block_raises(self, tmp_path: Path) -> None:
        path = tmp_path / "products.json"
        storage = FileStorage(path)
        products = [
            (ID_1, Product("hammer", Decimal(10), 5)),
        ]

        with pytest.raises(RuntimeError, match="block failed"):
            with storage.autosave(products):
                products.append(
                    (ID_2, Product("saw", Decimal(20), 7))
                )
                raise RuntimeError("block failed")

        assert [product_id for product_id, _ in storage.load()] == [
            ID_1,
            ID_2,
        ]


class TestTableRenderStr:
    def test_render_table_accepts_generator(self) -> None:
        products = [
            (ID_1, Product("hammer", Decimal(10), 5)),
            (ID_2, Product("saw", Decimal(20), 7)),
        ]

        data = ((product_id, product) for product_id, product in products)

        table = TableRenderStr.render_table(
            data,
            ("ID", "name", "price", "quantity"),
        )

        lines = table.splitlines()

        assert len(lines) == 4
        assert str(ID_1) in lines[2]
        assert str(ID_2) in lines[3]
        assert "hammer" in lines[2]
        assert "saw" in lines[3]


class TestAdminCount:
    def test_count_prints_number_and_does_not_change_store(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        store = crud_module.ProductCrud.from_pairs(
            [
                (ID_1, Product("hammer", Decimal(10), 5)),
                (ID_2, Product("saw", Decimal(20), 7)),
            ]
        )
        before_products = list(store)
        before_stats = stats_snapshot(store)

        assert admin.run_command(store, "count") is True

        assert capsys.readouterr().out == "2\n"
        assert list(store) == before_products
        assert stats_snapshot(store) == before_stats

    def test_count_prints_zero_for_empty_store(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        store = crud_module.ProductCrud.from_pairs([])

        assert admin.run_command(store, "count") is True

        assert capsys.readouterr().out == "0\n"

    def test_count_rejects_extra_arguments(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        store = crud_module.ProductCrud.from_pairs([])

        assert admin.run_command(store, "count all") is True

        assert capsys.readouterr().out == (
            "'count all' names a command but its arguments are invalid\n"
        )

    def test_help_text_contains_count_as_last_command(self) -> None:
        expected = (
            "Available commands:\n"
            "  help                                       show this message\n"
            "  exit                                       leave the console\n"
            "  show                                       print the whole store as a table\n"
            "  create <name...> <price> <quantity>        add a product, print its new id\n"
            "  read <id>                                  print the product with that id\n"
            "  update <id> <name...> <price> <quantity>   overwrite that product's fields\n"
            "  delete <id>                                remove the product with that id\n"
            "  stats                                      print call statistics of the CRUD commands\n"
            "  count                                      print the number of products in the store\n"
            "\n"
            "For create and update the price and quantity are the last two words of the\n"
            "line; everything before them is the product name, so it may contain spaces\n"
            '(for example "Gibson SG Junior") and needs no quoting.'
        )

        assert admin.HELP_TEXT == expected

    def test_count_command_enum(self) -> None:
        assert Command.COUNT.value == "count"
        assert Command("count") is Command.COUNT
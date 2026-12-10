from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from typing import Any

import pytest

from part6 import crud as crud_module
from part6 import run_admin as admin
from part6.decorators import collect_stats
from part6.enumerations import Command
from part6.models.product import (
    NAME_KEY,
    PRICE_KEY,
    PRICE_PRECISION,
    PRICE_STEP,
    QUANTITY_KEY,
    Product,
)
from part6.models.stats import CallStat
from part6.snowflake import snowflake_id as sf
from part6.snowflake.constants import NODE_ID_MAX, SEQUENCE_ID_MAX, TIMESTAMP_MS_MAX
from part6.table_render import TableRenderStr


ID_1 = 1_288_834_974_657_000_001
ID_2, ID_3 = ID_1 + 1, ID_1 + 2
COMMANDS = (Command.CREATE, Command.READ, Command.UPDATE, Command.DELETE)


def fields(
    name: str = "hammer", price: Decimal = Decimal(10), quantity: int = 10
) -> dict[str, Any]:
    return {NAME_KEY: name, PRICE_KEY: price, QUANTITY_KEY: quantity}


def make_crud(*ids: int) -> crud_module.ProductCrud:
    ids_iter: Iterator[int] = iter(ids)
    return crud_module.ProductCrud(id_generator=lambda: next(ids_iter))


def stats_snapshot(store: crud_module.ProductCrud) -> dict[Command, tuple[int, int]]:
    stats = store.command_name_to_stat
    return {
        cmd: (stats[cmd].amount_success, stats[cmd].amount_fail) for cmd in COMMANDS
    }


def assert_stats_delta(
    store: crud_module.ProductCrud,
    before: dict[Command, tuple[int, int]],
    expected: dict[Command, tuple[int, int]],
) -> None:
    after = stats_snapshot(store)
    for cmd in COMMANDS:
        success, fail = expected.get(cmd, (0, 0))
        assert after[cmd] == (before[cmd][0] + success, before[cmd][1] + fail)


class TestProduct:
    def test_normalization_rounding_and_constants(self) -> None:
        item = Product("  Cordless\t DRILL  ", Decimal("89.999"), 12)
        assert (PRICE_PRECISION, PRICE_STEP) == (2, Decimal("0.01"))
        assert (item.name, item.price, item.quantity) == (
            "cordless drill",
            Decimal("90.00"),
            12,
        )

    @pytest.mark.parametrize("name", ["", "  \t\n "])
    def test_rejects_blank_names(self, name: str) -> None:
        with pytest.raises(
            ValueError, match="^A product name cannot be empty or blank$"
        ):
            Product(name, Decimal(1), 0)

    @pytest.mark.parametrize(
        ("price", "message"),
        [
            (Decimal(0), "0"),
            (Decimal("-1.25"), "-1.25"),
            (Decimal("NaN"), "NaN"),
            (Decimal("Infinity"), "Infinity"),
            (Decimal("0.001"), "0.00"),
        ],
    )
    def test_rejects_invalid_prices(self, price: Decimal, message: str) -> None:
        with pytest.raises(
            ValueError, match=f"^A price must be a positive number, got {message}$"
        ):
            Product("valid", price, 0)

    def test_large_price_keeps_invalid_operation_and_quantity_allows_zero(self) -> None:
        with pytest.raises(InvalidOperation):
            Product("valid", Decimal("1e30"), 0)
        assert Product("valid", Decimal(1), 0).quantity == 0
        with pytest.raises(ValueError, match="^A quantity cannot be negative, got -1$"):
            Product("valid", Decimal(1), -1)

    def test_setters_normalize_and_keep_old_values_after_rejection(self) -> None:
        item = Product("hammer", Decimal(10), 3)
        item.name, item.price, item.quantity = " CLAW  HAMMER ", Decimal("2.345"), 0
        assert (item.name, item.price, item.quantity) == (
            "claw hammer",
            Decimal("2.35"),
            0,
        )
        for attribute, bad_value in (
            ("name", " "),
            ("price", Decimal("0.001")),
            ("quantity", -1),
        ):
            with pytest.raises(ValueError):
                setattr(item, attribute, bad_value)
        assert (item.name, item.price, item.quantity) == (
            "claw hammer",
            Decimal("2.35"),
            0,
        )

    def test_constructor_validation_order_and_string_format(self) -> None:
        with pytest.raises(ValueError, match="^A product name"):
            Product(" ", Decimal(0), -1)
        with pytest.raises(ValueError, match="^A price"):
            Product("valid", Decimal(0), -1)
        with pytest.raises(ValueError, match="^A quantity"):
            Product("valid", Decimal(1), -1)
        assert str(Product("Cordless Drill", Decimal("89.9"), 12)) == (
            "name: cordless drill, price: 89.90, quantity: 12"
        )

    def test_from_dict_checks_keys_ignores_extras_and_does_not_mutate(self) -> None:
        data = fields(" CORDLESS  DRILL ", Decimal("89.999"), 12)
        data["extra"] = "ignored"
        before = data.copy()
        item = Product.from_dict(data)
        assert (item.name, item.price, item.quantity) == (
            "cordless drill",
            Decimal("90.00"),
            12,
        )
        assert data == before
        for key in (NAME_KEY, PRICE_KEY, QUANTITY_KEY):
            broken = fields(" ", Decimal(0), -1)
            del broken[key]
            with pytest.raises(KeyError) as error:
                Product.from_dict(broken)
            assert error.value.args == (key,)

    def test_merged_data_is_new_partial_and_transactional(self) -> None:
        item = Product("hammer", Decimal(10), 5)
        changes: dict[str, Any] = {
            NAME_KEY: " CLAW HAMMER ",
            QUANTITY_KEY: 2,
            "extra": 1,
        }
        before = changes.copy()
        merged = item.get_merged_data(changes)
        empty = item.get_merged_data({})
        assert merged is not item and empty is not item
        assert (merged.name, merged.price, merged.quantity) == (
            "claw hammer",
            Decimal("10.00"),
            2,
        )
        assert (empty.name, empty.price, empty.quantity) == (
            "hammer",
            Decimal("10.00"),
            5,
        )
        with pytest.raises(ValueError):
            item.get_merged_data({NAME_KEY: "new", PRICE_KEY: Decimal(0)})
        assert changes == before
        assert (item.name, item.price, item.quantity) == ("hammer", Decimal("10.00"), 5)
        assert list(item.get_cell_representation(str(ID_1))) == [
            str(ID_1),
            "hammer",
            "10.00",
            "5",
        ]


class TestCallStat:
    def test_defaults_positional_order_and_assignment(self) -> None:
        assert (CallStat().amount_fail, CallStat().amount_success) == (0, 0)
        stat = CallStat(3, 7)
        assert (stat.amount_fail, stat.amount_success) == (3, 7)
        stat.amount_fail, stat.amount_success = 4, 8
        assert (stat.amount_fail, stat.amount_success) == (4, 8)

    @pytest.mark.parametrize("args", [(-1, 0), (0, -1)])
    def test_negative_constructor_values_are_rejected(
        self, args: tuple[int, int]
    ) -> None:
        with pytest.raises(
            ValueError, match="^A counter cannot have a negative value, got -1$"
        ):
            CallStat(*args)

    @pytest.mark.parametrize("attribute", ["amount_fail", "amount_success"])
    def test_negative_assignment_preserves_old_value(self, attribute: str) -> None:
        stat = CallStat(2, 5)
        with pytest.raises(
            ValueError, match="^A counter cannot have a negative value, got -1$"
        ):
            setattr(stat, attribute, -1)
        assert (stat.amount_fail, stat.amount_success) == (2, 5)

    @pytest.mark.parametrize(
        ("success", "fails", "rate"),
        [(2, 1, "66.67%"), (5, 0, "100.00%"), (0, 0, "0.00%"), (1, 30, "3.23%")],
    )
    def test_cell_representation(self, success: int, fails: int, rate: str) -> None:
        assert list(CallStat(fails, success).get_cell_representation("create")) == [
            "create",
            str(success),
            str(fails),
            rate,
        ]


class TestCollectStats:
    def test_counts_returns_including_none_and_only_allowed_exceptions(self) -> None:
        registry: dict[str, CallStat] = {}

        @collect_stats("op", registry, (ValueError,))
        def operation(value: int) -> int | None:
            "Original docstring."
            if value == 0:
                raise ValueError("bad")
            return None if value < 0 else value * 2

        assert (operation.__name__, operation.__doc__) == (
            "operation",
            "Original docstring.",
        )
        assert operation(4) == 8 and operation(-1) is None
        with pytest.raises(ValueError, match="bad"):
            operation(0)
        assert (registry["op"].amount_success, registry["op"].amount_fail) == (2, 1)

    def test_duplicate_key_raises_without_replacing_entry(self) -> None:
        previous = CallStat(2, 7)
        registry = {"create": previous}
        with pytest.raises(KeyError) as error:
            collect_stats("create", registry, (ValueError,))
        assert error.value.args == ("stats key 'create' is already registered",)
        assert registry["create"] is previous

    def test_unlisted_exception_and_empty_allowed_tuple_do_not_count_failure(
        self,
    ) -> None:
        registry: dict[str, CallStat] = {}

        @collect_stats("runtime", registry, (ValueError,))
        def runtime() -> None:
            raise RuntimeError("unexpected")

        @collect_stats("empty", registry, ())
        def empty(fail: bool) -> int:
            if fail:
                raise ValueError("not counted")
            return 1

        with pytest.raises(RuntimeError):
            runtime()
        assert empty(False) == 1
        with pytest.raises(ValueError):
            empty(True)
        assert (
            registry["runtime"].amount_success,
            registry["runtime"].amount_fail,
        ) == (0, 0)
        assert (registry["empty"].amount_success, registry["empty"].amount_fail) == (
            1,
            0,
        )


class TestSnowflakeGenerator:
    def test_factory_validation_order_and_epoch_boundary(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        now = [123]
        monkeypatch.setattr(sf, "read_current_millis", lambda _epoch: now[0])
        for node in (-1, NODE_ID_MAX + 1):
            with pytest.raises(
                ValueError,
                match=f"^node_id must be in \\[0, {NODE_ID_MAX}\\], got {node}$",
            ):
                sf.get_snowflake_id_generator(node_id=node, epoch_ms=124)
        with pytest.raises(
            ValueError, match="^epoch_ms must not be in the future, got 124$"
        ):
            sf.get_snowflake_id_generator(epoch_ms=124)
        assert sf.get_snowflake_id_generator(epoch_ms=123)() > 0

    def test_factory_does_not_consume_sequence_and_generators_are_independent(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sf, "read_current_millis", lambda _epoch: 500)
        first_gen = sf.get_snowflake_id_generator(node_id=3, epoch_ms=0)
        second_gen = sf.get_snowflake_id_generator(node_id=4, epoch_ms=0)
        first, second, independent = first_gen(), first_gen(), second_gen()
        assert [
            sf.decode_sequence_id(value) for value in (first, second, independent)
        ] == [0, 1, 0]
        assert (sf.decode_node_id(first), sf.decode_node_id(independent)) == (3, 4)
        assert 0 < first < second < 2**63 and 0 < independent < 2**63

    def test_sequence_overflow_raises_and_recovers(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        now = [50]
        monkeypatch.setattr(sf, "read_current_millis", lambda _epoch: now[0])
        generator = sf.get_snowflake_id_generator(epoch_ms=0)
        last = 0
        for _ in range(SEQUENCE_ID_MAX + 1):
            last = generator()
        assert sf.decode_sequence_id(last) == SEQUENCE_ID_MAX
        with pytest.raises(
            ValueError,
            match=f"^sequence_id must be in \\[0, {SEQUENCE_ID_MAX}\\], got {SEQUENCE_ID_MAX + 1}$",
        ):
            generator()
        now[0] += 1
        recovered = generator()
        assert (
            sf.decode_timestamp_ms(recovered, 0),
            sf.decode_sequence_id(recovered),
        ) == (51, 0)

    def test_timestamp_limit_is_inclusive(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        now = [TIMESTAMP_MS_MAX]
        monkeypatch.setattr(sf, "read_current_millis", lambda _epoch: now[0])
        generator = sf.get_snowflake_id_generator(epoch_ms=0)
        assert sf.decode_timestamp_ms(generator(), 0) == TIMESTAMP_MS_MAX
        now[0] += 1
        with pytest.raises(
            ValueError,
            match=f"^timestamp {TIMESTAMP_MS_MAX + 1} ms overflows {TIMESTAMP_MS_MAX} ms$",
        ):
            generator()


# ProductCrud ----------------------------------------------------------------


class TestProductCrud:
    def test_empty_storage_default_generator_and_stats_keys(self) -> None:
        store = crud_module.ProductCrud()
        assert store.id_to_product == {}
        assert tuple(store.command_name_to_stat) == COMMANDS
        assert all(
            isinstance(value, CallStat) for value in store.command_name_to_stat.values()
        )
        assert store.create_product(fields()) > 0

    def test_create_normalizes_uses_generator_once_and_does_not_change_fields(
        self,
    ) -> None:
        calls: list[int] = []

        def generate() -> int:
            calls.append(1)
            return ID_1

        store = crud_module.ProductCrud(generate)
        data = fields(" Cordless  Drill ", Decimal("89.999"), 12)
        data["extra"] = "ignored"
        before = data.copy()
        assert store.create_product(data) == ID_1 and calls == [1]
        assert data == before
        item = store.id_to_product[ID_1]
        assert (item.name, item.price, item.quantity) == (
            "cordless drill",
            Decimal("90.00"),
            12,
        )

    @pytest.mark.parametrize(
        ("data", "message"),
        [
            (fields(" "), "A product name cannot be empty or blank"),
            (fields(price=Decimal(0)), "A price must be a positive number, got 0"),
            (fields(quantity=-1), "A quantity cannot be negative, got -1"),
        ],
    )
    def test_invalid_create_does_not_call_generator_or_mutate_store(
        self, data: dict[str, Any], message: str
    ) -> None:
        calls: list[int] = []

        def generate() -> int:
            calls.append(1)
            return ID_1

        store = crud_module.ProductCrud(generate)
        before = stats_snapshot(store)
        with pytest.raises(ValueError, match=f"^{message}$"):
            store.create_product(data)
        assert calls == [] and store.id_to_product == {}
        assert_stats_delta(store, before, {Command.CREATE: (0, 1)})

    def test_duplicate_name_is_key_error_before_id_generation(self) -> None:
        ids = iter([ID_1])
        calls: list[int] = []

        def generate() -> int:
            calls.append(1)
            return next(ids)

        store = crud_module.ProductCrud(generate)
        store.create_product(fields("Cordless Drill"))
        before = stats_snapshot(store)
        with pytest.raises(ValueError):
            store.create_product(fields(" CORDLESS   DRILL ", Decimal(0)))
        with pytest.raises(KeyError) as error:
            store.create_product(fields(" CORDLESS   DRILL "))
        assert error.value.args == ("product name 'cordless drill' is already taken",)
        assert calls == [1] and tuple(store.id_to_product) == (ID_1,)
        assert_stats_delta(store, before, {Command.CREATE: (0, 2)})

    def test_generator_exception_propagates_without_mutation_or_unlisted_stat(
        self,
    ) -> None:
        def fail() -> int:
            raise RuntimeError("id service unavailable")

        store = crud_module.ProductCrud(fail)
        before = stats_snapshot(store)
        with pytest.raises(RuntimeError, match="id service unavailable"):
            store.create_product(fields())
        assert store.id_to_product == {}
        assert_stats_delta(store, before, {})

    def test_read_returns_same_object_and_missing_id_raises(self) -> None:
        store = make_crud(ID_1)
        store.create_product(fields())
        assert store.read_product(ID_1) is store.read_product(ID_1)
        with pytest.raises(KeyError) as error:
            store.read_product(ID_2)
        assert error.value.args == (f"no product with id {ID_2}",)

    def test_update_is_partial_replaces_object_and_preserves_order(self) -> None:
        store = make_crud(ID_1, ID_2)
        store.create_product(fields("hammer", Decimal(10), 5))
        store.create_product(fields("saw", Decimal(20), 7))
        old = store.read_product(ID_1)
        changes: dict[str, Any] = {NAME_KEY: " CLAW HAMMER ", QUANTITY_KEY: 2}
        before = changes.copy()
        updated = store.update_product(ID_1, changes)
        assert updated is store.read_product(ID_1) and updated is not old
        assert (old.name, old.price, old.quantity) == ("hammer", Decimal("10.00"), 5)
        assert (updated.name, updated.price, updated.quantity) == (
            "claw hammer",
            Decimal("10.00"),
            2,
        )
        assert changes == before and tuple(store.id_to_product) == (ID_1, ID_2)

    def test_update_allows_own_name_and_releases_old_name(self) -> None:
        store = make_crud(ID_1, ID_2, ID_3)
        store.create_product(fields("hammer"))
        store.update_product(ID_1, {NAME_KEY: " HAMMER "})
        store.update_product(ID_1, {NAME_KEY: "mallet"})
        assert store.create_product(fields("hammer")) == ID_2
        with pytest.raises(KeyError):
            store.create_product(fields("HAMMER"))
        assert store.create_product(fields("other")) == ID_3

    def test_update_conflicts_and_invalid_fields_are_transactional(self) -> None:
        store = make_crud(ID_1, ID_2)
        store.create_product(fields("hammer", Decimal(10), 5))
        store.create_product(fields("saw", Decimal(20), 7))
        old = store.read_product(ID_1)
        with pytest.raises(ValueError):
            store.update_product(ID_1, {NAME_KEY: "saw", PRICE_KEY: Decimal(0)})
        with pytest.raises(KeyError, match="product name 'saw' is already taken"):
            store.update_product(ID_1, {NAME_KEY: "saw", PRICE_KEY: Decimal(30)})
        with pytest.raises(ValueError):
            store.update_product(
                ID_1, {NAME_KEY: "new", PRICE_KEY: Decimal(0), QUANTITY_KEY: 1}
            )
        assert store.read_product(ID_1) is old
        assert (old.name, old.price, old.quantity) == ("hammer", Decimal("10.00"), 5)

    def test_update_checks_id_before_fields_and_delete_releases_name(self) -> None:
        store = make_crud(ID_1, ID_2)
        with pytest.raises(KeyError, match=f"no product with id {ID_2}"):
            store.update_product(ID_2, {PRICE_KEY: Decimal(0)})
        store.create_product(fields("hammer"))
        assert store.delete_product(ID_1) == ID_1
        assert store.id_to_product == {}
        with pytest.raises(KeyError, match=f"no product with id {ID_1}"):
            store.delete_product(ID_1)
        assert store.create_product(fields("HAMMER")) == ID_2

    def test_old_product_snapshot_survives_later_update(self) -> None:
        store = make_crud(ID_1)
        store.create_product(fields("hammer", Decimal(10), 5))
        snapshot = store.id_to_product
        store.update_product(ID_1, {PRICE_KEY: Decimal("12.50")})
        assert snapshot[ID_1].price == Decimal("10.00")
        assert store.id_to_product[ID_1].price == Decimal("12.50")

    def test_statistics_are_global_and_operations_have_separate_counters(self) -> None:
        first, second = make_crud(ID_1), make_crud()
        before = stats_snapshot(first)
        first.create_product(fields())
        first.read_product(ID_1)
        first.update_product(ID_1, {QUANTITY_KEY: 4})
        first.delete_product(ID_1)
        assert_stats_delta(second, before, {cmd: (1, 0) for cmd in COMMANDS})

    def test_allowed_failures_count_but_invalid_operation_does_not(self) -> None:
        store = make_crud(ID_1, ID_2)
        store.create_product(fields("hammer"))
        store.create_product(fields("saw"))
        before = stats_snapshot(store)
        operations: tuple[tuple[Any, tuple[Any, ...]], ...] = (
            (store.create_product, (fields(" "),)),
            (store.create_product, (fields("HAMMER"),)),
            (store.read_product, (ID_3,)),
            (store.update_product, (ID_1, {QUANTITY_KEY: -1})),
            (store.update_product, (ID_1, {NAME_KEY: "saw"})),
            (store.delete_product, (ID_3,)),
        )
        for operation, args in operations:
            with pytest.raises((ValueError, KeyError)):
                operation(*args)
        assert_stats_delta(
            store,
            before,
            {
                Command.CREATE: (0, 2),
                Command.READ: (0, 1),
                Command.UPDATE: (0, 2),
                Command.DELETE: (0, 1),
            },
        )
        before = stats_snapshot(store)
        with pytest.raises(InvalidOperation):
            store.create_product(fields(price=Decimal("1e30")))
        assert_stats_delta(store, before, {})


# Generic table renderer ------------------------------------------------------


class TestTableRenderStr:
    def test_renders_products_in_mapping_order_with_aligned_rows(self) -> None:
        data = {
            ID_1: Product("hammer", Decimal(10), 3),
            ID_2: Product("drill", Decimal("89.9"), 12),
        }
        table = TableRenderStr.render_table(data, ("ID", "name", "price", "quantity"))
        lines = table.splitlines()
        assert len(lines) == 4 and "hammer" in lines[2] and "drill" in lines[3]
        assert str(ID_1) in lines[2] and str(ID_2) in lines[3]
        assert all(line.startswith("|") and line.endswith("|") for line in lines)
        assert len({len(line) for line in lines}) == 1 and not table.endswith("\n")

    def test_same_renderer_handles_stats_and_empty_data(self) -> None:
        stats = {"create": CallStat(1, 2), "read": CallStat()}
        table = TableRenderStr.render_table(
            stats, ("command name", "success", "fails", "success rate")
        )
        assert all(value in table for value in ("create", "read", "66.67%", "0.00%"))
        empty = TableRenderStr.render_table({}, ("name", "price"))
        assert len(empty.splitlines()) == 2 and not empty.endswith("\n")

    @pytest.mark.parametrize("cells", [("one",), ("one", "two", "three")])
    def test_wrong_cell_count_raises_value_error(self, cells: tuple[str, ...]) -> None:
        class Row:
            def get_cell_representation(self, _cell_id: str) -> tuple[str, ...]:
                return cells

        with pytest.raises(ValueError):
            TableRenderStr.render_table({"row": Row()}, ("first", "second"))


# Console --------------------------------------------------------------------


class TestAdmin:
    def test_crud_commands_parse_multiword_name_and_integer_id(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        store = make_crud(ID_1)
        assert admin.run_command(store, "create Gibson SG Junior 89.99 12") is True
        assert capsys.readouterr().out == f"{ID_1}\n"
        assert admin.run_command(store, f"read {ID_1}") is True
        assert (
            capsys.readouterr().out
            == "name: gibson sg junior, price: 89.99, quantity: 12\n"
        )
        assert (
            admin.run_command(store, f"update {ID_1} Fender Jazzmaster 12.34 5") is True
        )
        assert (
            capsys.readouterr().out
            == "name: fender jazzmaster, price: 12.34, quantity: 5\n"
        )
        assert admin.run_command(store, f"delete {ID_1}") is True
        assert capsys.readouterr().out == f"{ID_1}\n" and store.id_to_product == {}

    def test_stats_command_uses_shared_stats_without_mutating_storage(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        store = make_crud(ID_1)
        store.create_product(fields())
        before_products, before_stats = store.id_to_product, stats_snapshot(store)
        assert admin.run_command(store, "stats") is True
        output = capsys.readouterr().out
        assert all(
            value in output for value in ("command name", "success rate", "create", "%")
        )
        assert store.id_to_product.keys() == before_products.keys()
        assert_stats_delta(store, before_stats, {})

    @pytest.mark.parametrize(
        ("line", "message"),
        [
            ("", "'' is not a command"),
            ("unknown", "'unknown' is not a command"),
            ("CREATE x 1 1", "'CREATE x 1 1' is not a command"),
            ("read 1 2", "'read 1 2' names a command but its arguments are invalid"),
            (
                "create 10.00 2",
                "'create 10.00 2' names a command but its arguments are invalid",
            ),
            (
                "stats create",
                "'stats create' names a command but its arguments are invalid",
            ),
            ("exit now", "'exit now' names a command but its arguments are invalid"),
        ],
    )
    def test_invalid_command_shapes(
        self, line: str, message: str, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert admin.run_command(make_crud(), line) is True
        assert capsys.readouterr().out == f"{message}\n"

    def test_parse_errors_and_crud_errors_propagate(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        store = make_crud()
        with pytest.raises(ValueError):
            admin.run_command(store, "update bad-id item bad-price bad-quantity")
        with pytest.raises(InvalidOperation):
            admin.run_command(store, "create item bad-price bad-quantity")
        with pytest.raises(ValueError):
            admin.run_command(store, "create item 1.00 bad-quantity")
        with pytest.raises(KeyError):
            admin.run_command(store, f"read {ID_1}")
        with pytest.raises(ValueError):
            admin.run_command(store, "create item 0 1")
        assert capsys.readouterr().out == ""


# Supplied StrEnum ------------------------------------------------------------


def test_command_enum_values_and_string_keys() -> None:
    assert [str(command) for command in Command] == [
        "help",
        "exit",
        "show",
        "create",
        "read",
        "update",
        "delete",
        "stats",
    ]
    assert Command.CREATE.value == "create"
    assert {Command.CREATE: 1}[Command.CREATE] == 1
    assert dict[str, int]({Command.CREATE: 1})["create"] == 1
    assert Command("create") is Command.CREATE

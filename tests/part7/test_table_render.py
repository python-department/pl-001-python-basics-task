from collections.abc import Sequence
from decimal import Decimal

import pytest
from src.part7.constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from src.part7.crud import ProductCrud
from src.part7.enumerations import Command
from src.part7.models.product import Product
from src.part7.models.stats import CallStat
from src.part7.table_render import CellRepresentable, TableRenderStr


class FakeRow:
    """A minimal CellRepresentable used to test the renderer in isolation."""

    def __init__(self, cells: Sequence[str]) -> None:
        self.cells = cells

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [cell_id, *self.cells]


def pairs() -> list[tuple[str, FakeRow]]:
    return [
        ("k1", FakeRow(["alpha", "1"])),
        ("k2", FakeRow(["b", "22"])),
    ]


def test_constants() -> None:
    assert TableRenderStr.COLUMN_DELIMITER == "|"


def test_render_table_accepts_a_generator_of_pairs() -> None:
    rendered = TableRenderStr.render_table(iter(pairs()), ("ID", "a", "b"))

    assert [cell.strip() for cell in rendered.splitlines()[2].split("|")[1:-1]] == [
        "k1",
        "alpha",
        "1",
    ]
    assert [cell.strip() for cell in rendered.splitlines()[3].split("|")[1:-1]] == [
        "k2",
        "b",
        "22",
    ]


def test_render_table_accepts_a_one_shot_iterator() -> None:
    def once() -> "object":
        yield "k1", FakeRow(["alpha"])

    rendered = TableRenderStr.render_table(once(), ("ID", "a"))

    assert len(rendered.splitlines()) == 3


def test_render_table_of_empty_data_keeps_only_the_top_rows() -> None:
    rendered = TableRenderStr.render_table(iter([]), TABLE_HEADERS_STATS)

    assert rendered == (
        "| command name | success | fails | success rate |\n"
        "|--------------|---------|-------|--------------|"
    )


def test_render_table_sizes_columns_by_the_longest_value() -> None:
    rendered = TableRenderStr.render_table(pairs(), ("ID", "a", "b"))
    lines = rendered.splitlines()

    assert len({len(line) for line in lines}) == 1
    for line in lines:
        assert line.startswith("|") and line.endswith("|")

    separator_widths = [len(cell) for cell in lines[1].split("|")[1:-1]]
    assert separator_widths == [4, 7, 4]


def test_render_table_follows_the_data_order() -> None:
    rendered = TableRenderStr.render_table(
        [("b", FakeRow(["x"])), ("a", FakeRow(["y"]))], ("ID", "val")
    )
    lines = rendered.splitlines()

    assert lines[2].startswith("| b ")
    assert lines[3].startswith("| a ")


def test_render_table_can_be_called_without_an_instance() -> None:
    rendered = TableRenderStr.render_table([("a", FakeRow(["1"]))], ("ID", "val"))

    assert rendered.startswith("| ID")


def test_render_table_rejects_too_many_cells() -> None:
    with pytest.raises(ValueError):
        TableRenderStr.render_table([("a", FakeRow(["1", "extra"]))], ("ID", "val"))


def test_render_table_rejects_too_few_cells() -> None:
    with pytest.raises(ValueError):
        TableRenderStr.render_table([("a", FakeRow([]))], ("ID", "val"))


def test_render_table_of_a_crud_store() -> None:
    crud = ProductCrud.from_pairs(
        [(1, Product("cordless drill", Decimal("89.90"), 12))]
    )

    rendered = TableRenderStr.render_table(crud, TABLE_HEADERS_PRODUCT)
    lines = rendered.splitlines()

    assert [cell.strip() for cell in lines[0].split("|")[1:-1]] == list(
        TABLE_HEADERS_PRODUCT
    )
    assert [cell.strip() for cell in lines[2].split("|")[1:-1]] == [
        "1",
        "cordless drill",
        "89.90",
        "12",
    ]


def test_render_table_of_the_statistics() -> None:
    data = [
        (Command.CREATE, CallStat(amount_fail=1, amount_success=2)),
        (Command.READ, CallStat()),
    ]

    rendered = TableRenderStr.render_table(data, TABLE_HEADERS_STATS)

    assert rendered == (
        "| command name | success | fails | success rate |\n"
        "|--------------|---------|-------|--------------|\n"
        "| create       | 2       | 1     | 66.67%       |\n"
        "| read         | 0       | 0     | 0.00%        |"
    )


def test_cell_representable_protocol_is_satisfied() -> None:
    row: CellRepresentable = FakeRow(["1"])
    product: CellRepresentable = Product("saw", Decimal("1.00"), 1)
    stat: CellRepresentable = CallStat()

    assert row.get_cell_representation("id") == ["id", "1"]
    assert product.get_cell_representation("id")[0] == "id"
    assert stat.get_cell_representation("id")[0] == "id"

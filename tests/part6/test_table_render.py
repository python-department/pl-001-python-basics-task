from collections.abc import Sequence

import pytest
from src.part6.constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from src.part6.enumerations import Command
from src.part6.models.stats import CallStat
from src.part6.table_render import CellRepresentable, TableRenderStr


class FakeRow:
    """A minimal CellRepresentable used to test the renderer in isolation."""

    def __init__(self, cells: Sequence[str]) -> None:
        self.cells = cells

    def get_cell_representation(self, cell_id: str) -> Sequence[str]:
        return [cell_id, *self.cells]


def test_constants() -> None:
    assert TableRenderStr.COLUMN_DELIMITER == "|"
    assert TABLE_HEADERS_PRODUCT == ("ID", "name", "price", "quantity")
    assert TABLE_HEADERS_STATS == ("command name", "success", "fails", "success rate")


def test_render_table_of_the_task_example() -> None:
    data = {
        Command.CREATE: CallStat(amount_fail=1, amount_success=2),
        Command.READ: CallStat(),
        Command.UPDATE: CallStat(amount_fail=30, amount_success=1),
        Command.DELETE: CallStat(amount_success=5),
    }

    rendered = TableRenderStr.render_table(data, TABLE_HEADERS_STATS)

    assert rendered == (
        "| command name | success | fails | success rate |\n"
        "|--------------|---------|-------|--------------|\n"
        "| create       | 2       | 1     | 66.67%       |\n"
        "| read         | 0       | 0     | 0.00%        |\n"
        "| update       | 1       | 30    | 3.23%        |\n"
        "| delete       | 5       | 0     | 100.00%      |"
    )


def test_render_table_of_an_empty_mapping_keeps_only_the_top_rows() -> None:
    rendered = TableRenderStr.render_table({}, TABLE_HEADERS_STATS)

    assert rendered == (
        "| command name | success | fails | success rate |\n"
        "|--------------|---------|-------|--------------|"
    )


def test_render_table_sizes_columns_by_the_longest_value() -> None:
    data = {
        "k1": FakeRow(["alpha", "1"]),
        "very-long-key": FakeRow(["b", "22"]),
    }
    headers = ("ID", "name", "qty")

    rendered = TableRenderStr.render_table(data, headers)
    lines = rendered.splitlines()

    # Every row is framed by the delimiter and holds the same number of
    # cells; no value is truncated.
    assert len({len(line) for line in lines}) == 1
    for line in lines:
        assert line.startswith("|") and line.endswith("|")

    assert [cell.strip() for cell in lines[0].split("|")[1:-1]] == list(headers)
    assert [cell.strip() for cell in lines[2].split("|")[1:-1]] == [
        "k1",
        "alpha",
        "1",
    ]
    assert [cell.strip() for cell in lines[3].split("|")[1:-1]] == [
        "very-long-key",
        "b",
        "22",
    ]

    # Every column is as wide as its longest value, header counted: the
    # separator matches those widths exactly.
    separator_widths = [len(cell) for cell in lines[1].split("|")[1:-1]]
    assert separator_widths == [15, 7, 5]


def test_render_table_follows_the_data_order() -> None:
    data = {"b": FakeRow(["x"]), "a": FakeRow(["y"])}

    lines = TableRenderStr.render_table(data, ("ID", "val")).splitlines()

    assert lines[2].startswith("| b ")
    assert lines[3].startswith("| a ")


def test_render_table_can_be_called_without_an_instance() -> None:
    rendered = TableRenderStr.render_table({"a": FakeRow(["1"])}, ("ID", "val"))

    assert rendered.startswith("| ID")


def test_render_table_rejects_too_many_cells() -> None:
    data = {"a": FakeRow(["1", "extra"])}

    with pytest.raises(ValueError):
        TableRenderStr.render_table(data, ("ID", "val"))


def test_render_table_rejects_too_few_cells() -> None:
    data = {"a": FakeRow([])}

    with pytest.raises(ValueError):
        TableRenderStr.render_table(data, ("ID", "val"))


def test_cell_representable_protocol_is_satisfied() -> None:
    # Both models describe their rows through the same protocol.
    row: CellRepresentable = FakeRow(["1"])
    stat: CellRepresentable = CallStat()

    assert row.get_cell_representation("id") == ["id", "1"]
    assert stat.get_cell_representation("id")[0] == "id"

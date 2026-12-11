from src.part7.constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from src.part7.enumerations import Command


def test_command_members() -> None:
    assert [command.value for command in Command] == [
        "help",
        "exit",
        "show",
        "create",
        "read",
        "update",
        "delete",
        "stats",
        "count",
    ]


def test_count_command_value() -> None:
    assert Command.COUNT == "count"
    assert Command.COUNT.value == "count"


def test_table_headers() -> None:
    assert TABLE_HEADERS_PRODUCT == ("ID", "name", "price", "quantity")
    assert TABLE_HEADERS_STATS == (
        "command name",
        "success",
        "fails",
        "success rate",
    )

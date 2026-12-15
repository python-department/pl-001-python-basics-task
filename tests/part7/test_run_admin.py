import json
from decimal import Decimal, InvalidOperation
from itertools import count
from pathlib import Path

import pytest
from src.part7.constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from src.part7.crud import ProductCrud
from src.part7.run_admin import (
    HELP_TEXT,
    PROMPT,
    _build_fields,
    _parse_storage_path,
    main,
    run_command,
)
from src.part7.table_render import TableRenderStr


def make_crud() -> tuple[ProductCrud, list[int]]:
    generated: list[int] = []
    ids = count(1)

    def generator() -> int:
        product_id = next(ids)
        generated.append(product_id)
        return product_id

    return ProductCrud(id_generator=generator), generated


def run(
    crud: ProductCrud, line: str, capsys: pytest.CaptureFixture[str]
) -> tuple[bool, str]:
    result = run_command(crud, line)
    return result, capsys.readouterr().out


def create(
    crud: ProductCrud,
    name: str = "saw",
    capsys: pytest.CaptureFixture[str] | None = None,
) -> None:
    run_command(crud, f"create {name} 1.00 3")
    if capsys is not None:
        capsys.readouterr()


def stat_counts(crud: ProductCrud) -> dict[str, tuple[int, int]]:
    return {
        str(key): (stat.amount_success, stat.amount_fail)
        for key, stat in crud.command_name_to_stat.items()
    }


def feed(monkeypatch: pytest.MonkeyPatch, lines: list[str]) -> list[str]:
    """Replace ``input`` with ``lines`` and record the prompts asked."""
    remaining = iter(lines)
    prompts: list[str] = []

    def fake_input(prompt: str = "") -> str:
        prompts.append(prompt)
        try:
            return next(remaining)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", fake_input)
    return prompts


# --- Constants and help ---------------------------------------------------


def test_prompt() -> None:
    assert PROMPT == "admin> "


def test_help_text_lists_nine_commands_with_count_last() -> None:
    commands = [line.split()[0] for line in HELP_TEXT.splitlines()[1:10]]

    assert commands == [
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


def test_help_text_matches_the_task_exactly() -> None:
    assert HELP_TEXT == (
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


def test_help_prints_the_help_text(capsys: pytest.CaptureFixture[str]) -> None:
    crud, _ = make_crud()

    returned, out = run(crud, "help", capsys)

    assert returned is True
    assert out == HELP_TEXT + "\n"


def test_exit_returns_false_and_prints_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    returned, out = run(crud, "exit", capsys)

    assert returned is False
    assert out == ""


# --- count ----------------------------------------------------------------


def test_count_prints_the_number_of_products(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    _, out = run(crud, "count", capsys)
    assert out == "0\n"

    create(crud, capsys=capsys)
    _, out = run(crud, "count", capsys)
    assert out == "1\n"

    create(crud, "hammer", capsys=capsys)
    _, out = run(crud, "count", capsys)
    assert out == "2\n"


def test_count_returns_true_and_does_not_change_the_store(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, capsys=capsys)
    before = stat_counts(crud)

    returned, out = run(crud, "count", capsys)

    assert returned is True
    assert out == "1\n"
    assert stat_counts(crud) == before
    assert len(crud) == 1


def test_count_of_an_empty_store_prints_zero(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    _, out = run(crud, "count", capsys)

    assert out == "0\n"


def test_count_with_arguments_is_invalid(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    _, out = run(crud, "count all", capsys)

    assert out == "'count all' names a command but its arguments are invalid\n"


def test_count_is_case_sensitive(capsys: pytest.CaptureFixture[str]) -> None:
    crud, _ = make_crud()

    _, out = run(crud, "COUNT", capsys)

    assert out == "'COUNT' is not a command\n"


# --- Other commands -------------------------------------------------------


def test_show_of_an_empty_store_exact(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    _, out = run(crud, "show", capsys)

    expected = TableRenderStr.render_table(crud, TABLE_HEADERS_PRODUCT)
    assert out == expected + "\n"


def test_show_renders_the_products(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, "gibson sg junior", capsys)

    _, out = run(crud, "show", capsys)

    expected = TableRenderStr.render_table(crud, TABLE_HEADERS_PRODUCT)
    assert out == expected + "\n"
    last_row = [cell.strip() for cell in out.splitlines()[-1].split("|")[1:-1]]
    assert last_row == ["1", "gibson sg junior", "1.00", "3"]


def test_create_prints_only_the_id_and_uses_a_multiword_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, generated = make_crud()

    _, out = run(crud, "create Gibson SG Junior 89.90 12", capsys)

    assert out == f"{generated[0]}\n"
    product = crud.read_product(generated[0])
    assert (product.name, product.price, product.quantity) == (
        "gibson sg junior",
        Decimal("89.90"),
        12,
    )


def test_read_prints_the_string_representation(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, capsys=capsys)
    product = crud.read_product(1)

    _, out = run(crud, "read 001", capsys)

    assert out == f"{product}\n"


def test_update_prints_the_new_product(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, capsys=capsys)

    _, out = run(crud, "update 1 new 2.50 5", capsys)

    product = crud.read_product(1)
    assert out == f"{product}\n"
    assert product.name == "new"


def test_delete_prints_the_id(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, capsys=capsys)

    _, out = run(crud, "delete 1", capsys)

    assert out == "1\n"
    assert len(crud) == 0


def test_stats_command(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, capsys=capsys)
    run_command(crud, "read 1")
    capsys.readouterr()

    _, out = run(crud, "stats", capsys)

    expected = TableRenderStr.render_table(
        crud.command_name_to_stat.items(), TABLE_HEADERS_STATS
    )
    assert out == expected + "\n"
    labels = [line.strip("|").split("|")[0].strip() for line in out.splitlines()[2:]]
    assert labels == ["create", "read", "update", "delete"]


def test_unknown_command(capsys: pytest.CaptureFixture[str]) -> None:
    crud, _ = make_crud()

    for line in ("frobnicate", "", "  "):
        returned, out = run(crud, line, capsys)
        assert returned is True
        assert out == f"{line!r} is not a command\n"


def test_valid_command_with_wrong_argument_count(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    bad_lines = (
        "read 1 2",
        "read",
        "create 89.90 12",
        "create a 1.00",
        "update 1 2.00",
        "delete 1 2",
        "stats create",
        "exit now",
        "show more",
        "count all",
    )

    for line in bad_lines:
        returned, out = run(crud, line, capsys)
        assert returned is True
        assert out == f"{line!r} names a command but its arguments are invalid\n"


def test_argument_errors_reach_the_caller_and_do_not_touch_the_store(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    stats_before = stat_counts(crud)

    with pytest.raises(ValueError, match="invalid literal for int"):
        run_command(crud, "read abc")

    with pytest.raises(InvalidOperation):
        run_command(crud, "create x not-a-price 1")

    with pytest.raises(ValueError, match="invalid literal for int"):
        run_command(crud, "update 1 x 2.00 notanint")

    assert len(crud) == 0
    assert stat_counts(crud) == stats_before


def test_store_errors_reach_the_caller(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    with pytest.raises(KeyError, match="no product with id 42"):
        run_command(crud, "read 42")

    with pytest.raises(KeyError, match="already taken"):
        create(crud, capsys=capsys)
        run_command(crud, "create saw 1.00 3")


# --- Command line ---------------------------------------------------------


def test_parse_storage_path_reads_the_only_argument(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sys.argv", ["run_admin", "data/store.json"])

    assert _parse_storage_path() == Path("data/store.json")


def test_parse_storage_path_requires_the_argument(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sys.argv", ["run_admin"])

    with pytest.raises(SystemExit):
        _parse_storage_path()


def test_parse_storage_path_rejects_extra_arguments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sys.argv", ["run_admin", "a.json", "b.json"])

    with pytest.raises(SystemExit):
        _parse_storage_path()


def test_build_fields_normalises_the_three_words() -> None:
    assert _build_fields(["  Saw", "Big"], "10.005", "3") == {
        "name": "  Saw Big",
        "price": Decimal("10.005"),
        "quantity": 3,
    }


def test_build_fields_rejects_a_bad_price() -> None:
    with pytest.raises(InvalidOperation):
        _build_fields(["saw"], "free", "3")


# --- main -----------------------------------------------------------------


def test_main_starts_from_an_empty_file_and_saves_on_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store.json"
    feed(monkeypatch, ["create saw 1.00 3", "create hammer 2.00 5", "exit"])

    main(path)

    saved = json.loads(path.read_text())
    assert [product["name"] for product in saved.values()] == ["saw", "hammer"]
    first = next(iter(saved))
    assert saved[first]["price"] == "1.00"
    assert saved[first]["quantity"] == 3


def test_main_loads_the_products_of_an_existing_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store.json"
    path.write_text(json.dumps({"1": {"name": "saw", "price": "1.00", "quantity": 3}}))
    feed(monkeypatch, ["count", "exit"])

    main(path)

    out = capsys.readouterr().out
    assert "1\n" in out


def test_main_keeps_the_data_between_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store.json"
    feed(monkeypatch, ["create saw 1.00 3", "exit"])
    main(path)

    feed(monkeypatch, ["count", "exit"])
    main(path)

    assert [product["name"] for product in json.loads(path.read_text()).values()] == [
        "saw"
    ]


def test_main_saves_even_when_it_is_interrupted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store.json"
    lines = iter(["create saw 1.00 3"])

    def fake_input(prompt: str = "") -> str:
        try:
            return next(lines)
        except StopIteration:
            raise KeyboardInterrupt from None

    monkeypatch.setattr("builtins.input", fake_input)

    with pytest.raises(KeyboardInterrupt):
        main(path)

    assert [product["name"] for product in json.loads(path.read_text()).values()] == [
        "saw"
    ]


def test_main_reports_errors_and_keeps_running(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store.json"
    feed(monkeypatch, ["read 42", "help", "exit"])

    main(path)

    out = capsys.readouterr().out
    assert "led to an error: 'no product with id 42'" in out
    assert HELP_TEXT in out


def test_main_raises_when_the_input_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store.json"
    feed(monkeypatch, [])

    with pytest.raises(EOFError):
        main(path)


def test_main_creates_the_file_of_a_missing_storage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "deep" / "store.json"
    feed(monkeypatch, ["exit"])

    main(path)

    assert json.loads(path.read_text()) == {}


def test_main_uses_the_prompt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "store.json"
    prompts = feed(monkeypatch, ["exit"])

    main(path)

    assert prompts == [PROMPT]

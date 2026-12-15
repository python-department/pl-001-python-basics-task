from decimal import Decimal, InvalidOperation
from itertools import count

import pytest
from src.part5.run_admin import HELP_TEXT as PART5_HELP_TEXT
from src.part6.constants import TABLE_HEADERS_PRODUCT, TABLE_HEADERS_STATS
from src.part6.crud import ProductCrud
from src.part6.run_admin import HELP_TEXT, PROMPT, main, run_command
from src.part6.table_render import TableRenderStr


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


def test_prompt() -> None:
    assert PROMPT == "admin> "


def test_help_text_matches_part5() -> None:
    assert HELP_TEXT == PART5_HELP_TEXT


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


def test_show_of_an_empty_store_exact(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()

    _, out = run(crud, "show", capsys)

    expected = TableRenderStr.render_table({}, TABLE_HEADERS_PRODUCT)
    assert out == expected + "\n"


def test_show_renders_the_products(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, "gibson sg junior", capsys)

    _, out = run(crud, "show", capsys)

    expected = TableRenderStr.render_table(crud.id_to_product, TABLE_HEADERS_PRODUCT)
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
    assert product.name == "gibson sg junior"
    assert product.price == Decimal("89.90")
    assert product.quantity == 12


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
    assert crud.id_to_product == {}


def test_stats_command(
    capsys: pytest.CaptureFixture[str],
) -> None:
    crud, _ = make_crud()
    create(crud, capsys=capsys)
    run_command(crud, "read 1")
    capsys.readouterr()

    _, out = run(crud, "stats", capsys)

    expected = TableRenderStr.render_table(
        crud.command_name_to_stat, TABLE_HEADERS_STATS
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


def test_commands_are_case_sensitive(capsys: pytest.CaptureFixture[str]) -> None:
    crud, _ = make_crud()

    _, out = run(crud, "HELP", capsys)

    assert out == "'HELP' is not a command\n"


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

    # Nothing reached the store, and the statistics are unchanged.
    assert crud.id_to_product == {}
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


def test_main_uses_the_prompt_and_stops_at_exit(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    lines = iter(["help", "exit", "show"])
    prompts: list[str] = []

    def fake_input(prompt: str = "") -> str:
        prompts.append(prompt)
        return next(lines)

    monkeypatch.setattr("builtins.input", fake_input)

    main()

    out = capsys.readouterr().out

    # Every round asks for input with PROMPT; "show" after "exit" is never
    # reached because main() stops at the exit command.
    assert prompts == [PROMPT, PROMPT]
    assert HELP_TEXT in out
    assert "command name" not in out.split(HELP_TEXT)[-1]


def test_main_handles_errors_and_keeps_running(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    lines = iter(["read 42", "help", "exit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(lines))

    main()

    out = capsys.readouterr().out
    assert "led to an error: 'no product with id 42'" in out
    assert HELP_TEXT in out

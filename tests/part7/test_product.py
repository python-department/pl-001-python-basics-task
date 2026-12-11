from decimal import Decimal, InvalidOperation

import pytest
from src.part7.models.product import (
    NAME_KEY,
    PRICE_KEY,
    PRICE_PRECISION,
    PRICE_STEP,
    QUANTITY_KEY,
    Product,
)


def test_constants() -> None:
    assert NAME_KEY == "name"
    assert PRICE_KEY == "price"
    assert QUANTITY_KEY == "quantity"
    assert PRICE_PRECISION == 2
    assert PRICE_STEP == Decimal("0.01")


def make_product() -> Product:
    return Product("Cordless Drill", Decimal("89.90"), 12)


def test_name_is_normalised() -> None:
    product = Product("  Cordless\t\tDrill   MK2 ", Decimal("1.00"), 1)

    assert product.name == "cordless drill mk2"


def test_name_rejects_blank_values() -> None:
    with pytest.raises(ValueError, match="A product name cannot be empty or blank"):
        Product("   \t ", Decimal("1.00"), 1)


def test_price_is_rounded_half_up() -> None:
    assert Product("x", Decimal("2.345"), 1).price == Decimal("2.35")


def test_price_rejects_non_positive_values() -> None:
    for bad_price in (Decimal(0), Decimal(-5), Decimal("0.001"), Decimal("NaN")):
        with pytest.raises(ValueError, match="A price must be a positive number"):
            Product("x", bad_price, 1)


def test_quantity_rejects_negative_values() -> None:
    with pytest.raises(ValueError, match=r"A quantity cannot be negative, got -1"):
        Product("x", Decimal("1.00"), -1)


def test_setters_keep_the_product_consistent() -> None:
    product = make_product()

    product.name = "  New  Name  "
    product.price = Decimal("10.005")
    product.quantity = 0

    assert (product.name, str(product.price), product.quantity) == (
        "new name",
        "10.01",
        0,
    )
    assert str(product) == "name: new name, price: 10.01, quantity: 0"


def test_str_shows_the_price_with_two_digits() -> None:
    assert str(make_product()) == "name: cordless drill, price: 89.90, quantity: 12"


def test_from_dict_builds_a_normalised_product() -> None:
    product = Product.from_dict(
        {"name": "  Saw ", "price": Decimal("1.005"), "quantity": 3}
    )

    assert (product.name, product.price, product.quantity) == (
        "saw",
        Decimal("1.01"),
        3,
    )


def test_from_dict_reads_a_json_price_string() -> None:
    product = Product.from_dict(
        {"name": "  Saw ", "price": "1.0050", "quantity": 3}, json=True
    )

    assert product.price == Decimal("1.01")
    assert isinstance(product.price, Decimal)


def test_from_dict_of_json_keeps_a_price_that_is_already_a_decimal() -> None:
    product = Product.from_dict(
        {"name": "saw", "price": Decimal("2.50"), "quantity": 1}, json=True
    )

    assert product.price == Decimal("2.50")


def test_from_dict_of_json_rejects_a_price_that_is_not_a_number() -> None:
    with pytest.raises(InvalidOperation):
        Product.from_dict({"name": "saw", "price": "free", "quantity": 1}, json=True)


def test_from_dict_requires_all_keys() -> None:
    complete = {"name": "saw", "price": Decimal("1.00"), "quantity": 3}

    for missing_key in (NAME_KEY, PRICE_KEY, QUANTITY_KEY):
        fields = dict(complete)
        del fields[missing_key]

        with pytest.raises(KeyError):
            Product.from_dict(fields)


def test_from_dict_validates_the_values() -> None:
    with pytest.raises(ValueError):
        Product.from_dict({"name": "  ", "price": Decimal("1.00"), "quantity": 3})


def test_from_dict_ignores_extra_keys_and_does_not_modify_the_input() -> None:
    fields: dict[str, object] = {
        "name": "saw",
        "price": Decimal("1.00"),
        "quantity": 3,
        "extra": "ignored",
    }
    snapshot = dict(fields)

    Product.from_dict(fields)

    assert fields == snapshot


def test_from_dict_of_json_does_not_modify_the_input() -> None:
    fields: dict[str, object] = {
        "name": "saw",
        "price": "1.0050",
        "quantity": 3,
        "extra": "ignored",
    }
    snapshot = dict(fields)

    Product.from_dict(fields, json=True)

    assert fields == snapshot


def test_to_dict_of_the_task_example() -> None:
    product = make_product()

    assert product.to_dict() == {
        "name": "cordless drill",
        "price": Decimal("89.90"),
        "quantity": 12,
    }


def test_to_dict_json_of_the_task_example() -> None:
    product = make_product()

    assert product.to_dict(json=True) == {
        "name": "cordless drill",
        "price": "89.90",
        "quantity": 12,
    }


def test_to_dict_always_writes_two_fractional_digits() -> None:
    product = Product("x", Decimal(10), 1)

    assert product.to_dict(json=True)[PRICE_KEY] == "10.00"
    assert product.to_dict()[PRICE_KEY] == Decimal("10.00")


def test_to_dict_returns_a_new_dictionary_every_time() -> None:
    product = make_product()

    first = product.to_dict()
    first[NAME_KEY] = "changed"
    first["extra"] = 1

    assert product.to_dict() == {
        "name": "cordless drill",
        "price": Decimal("89.90"),
        "quantity": 12,
    }


def test_round_trip_through_a_json_dictionary() -> None:
    original = Product("  Gibson SG Junior ", Decimal("899.995"), 3)

    restored = Product.from_dict(original.to_dict(json=True), json=True)

    assert restored.name == original.name
    assert restored.price == original.price
    assert restored.quantity == original.quantity
    assert str(restored) == str(original)


def test_get_merged_data_replaces_only_the_given_fields() -> None:
    merged = make_product().get_merged_data({"price": Decimal("79.99")})

    assert merged is not make_product()
    assert (merged.name, merged.price, merged.quantity) == (
        "cordless drill",
        Decimal("79.99"),
        12,
    )


def test_get_merged_data_with_an_empty_dict_copies_the_product() -> None:
    product = make_product()

    merged = product.get_merged_data({})

    assert merged is not product
    assert str(merged) == str(product)


def test_get_merged_data_rejects_invalid_values() -> None:
    product = make_product()

    with pytest.raises(ValueError):
        product.get_merged_data({"price": Decimal(-1)})

    assert product.price == Decimal("89.90")


def test_get_cell_representation() -> None:
    assert list(make_product().get_cell_representation("42")) == [
        "42",
        "cordless drill",
        "89.90",
        "12",
    ]

from decimal import Decimal, InvalidOperation

import pytest
from src.part6.models.product import (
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


def test_name_reassignment_keeps_the_old_value_on_error() -> None:
    product = make_product()

    with pytest.raises(ValueError):
        product.name = ""

    assert product.name == "cordless drill"

    product.name = " New   Name "
    assert product.name == "new name"


def test_price_is_rounded_half_up() -> None:
    product = Product("x", Decimal("2.345"), 1)

    assert product.price == Decimal("2.35")
    assert str(product.price) == "2.35"


def test_price_accepts_an_integer() -> None:
    product = Product("x", 10, 1)  # type: ignore[arg-type]

    assert product.price == Decimal("10.00")


def test_price_rejects_non_positive_values() -> None:
    for bad_price in (Decimal(0), Decimal(-5), Decimal("-0.01")):
        with pytest.raises(
            ValueError,
            match=rf"A price must be a positive number, got {bad_price}",
        ):
            Product("x", bad_price, 1)


def test_price_rejects_a_value_that_rounds_to_zero() -> None:
    with pytest.raises(
        ValueError, match=r"A price must be a positive number, got 0\.00"
    ):
        Product("x", Decimal("0.001"), 1)


def test_price_rejects_nan_and_infinities_before_rounding() -> None:
    for bad_price in (Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")):
        with pytest.raises(
            ValueError,
            match=rf"A price must be a positive number, got {bad_price}",
        ):
            Product("x", bad_price, 1)


def test_price_reassignment_keeps_the_old_value_on_error() -> None:
    product = make_product()

    with pytest.raises(ValueError):
        product.price = Decimal("0.001")

    assert product.price == Decimal("89.90")


def test_huge_price_raises_invalid_operation() -> None:
    with pytest.raises(InvalidOperation):
        Product("x", Decimal("1e30"), 1)


def test_quantity_rejects_negative_values() -> None:
    with pytest.raises(ValueError, match=r"A quantity cannot be negative, got -1"):
        Product("x", Decimal("1.00"), -1)


def test_quantity_allows_zero() -> None:
    assert Product("x", Decimal("1.00"), 0).quantity == 0


def test_quantity_reassignment_keeps_the_old_value_on_error() -> None:
    product = make_product()

    with pytest.raises(ValueError):
        product.quantity = -5

    assert product.quantity == 12


def test_validation_order_is_name_price_quantity() -> None:
    with pytest.raises(ValueError, match="name cannot be empty"):
        Product("", Decimal(-1), -1)

    with pytest.raises(ValueError, match="positive number"):
        Product("ok", Decimal(0), -1)


def test_str_shows_the_price_with_two_digits() -> None:
    assert str(make_product()) == ("name: cordless drill, price: 89.90, quantity: 12")


def test_from_dict_builds_a_normalised_product() -> None:
    fields = {"name": "  Saw ", "price": Decimal("1.005"), "quantity": 3}

    product = Product.from_dict(fields)

    assert (product.name, product.price, product.quantity) == (
        "saw",
        Decimal("1.01"),
        3,
    )


def test_from_dict_ignores_extra_keys_and_does_not_modify_the_input() -> None:
    fields = {
        "name": "saw",
        "price": Decimal("1.00"),
        "quantity": 3,
        "extra": "ignored",
    }
    snapshot = dict(fields)

    Product.from_dict(fields)

    assert fields == snapshot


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


def test_get_merged_data_replaces_only_the_given_fields() -> None:
    product = make_product()

    merged = product.get_merged_data({"price": Decimal("79.99")})

    assert merged is not product
    assert (merged.name, merged.price, merged.quantity) == (
        "cordless drill",
        Decimal("79.99"),
        12,
    )
    # The original product is not changed.
    assert product.price == Decimal("89.90")


def test_get_merged_data_with_an_empty_dict_copies_the_product() -> None:
    product = make_product()

    merged = product.get_merged_data({})

    assert merged is not product
    assert str(merged) == str(product)


def test_get_merged_data_keeps_a_zero_quantity() -> None:
    product = Product("x", Decimal("1.00"), 0)

    merged = product.get_merged_data({"quantity": 0})

    assert merged.quantity == 0


def test_get_merged_data_ignores_extra_keys_and_does_not_modify_the_input() -> None:
    product = make_product()
    fields = {"name": "new", "extra": 1}
    snapshot = dict(fields)

    merged = product.get_merged_data(fields)

    assert merged.name == "new"
    assert fields == snapshot


def test_get_merged_data_rejects_invalid_values() -> None:
    product = make_product()

    with pytest.raises(ValueError):
        product.get_merged_data({"price": Decimal(-1)})

    # The original product keeps its values.
    assert product.price == Decimal("89.90")


def test_get_cell_representation() -> None:
    cells = make_product().get_cell_representation("42")

    assert list(cells) == ["42", "cordless drill", "89.90", "12"]

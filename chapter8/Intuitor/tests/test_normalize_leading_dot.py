"""Regression: a decimal written without a leading zero keeps its point and sign."""

from evaluate_from_cache import extract_and_normalize_answer, normalize_number


def test_leading_dot_decimal():
    assert extract_and_normalize_answer(r"\boxed{.5}") == "0.5"


def test_negative_leading_dot_decimal():
    assert extract_and_normalize_answer(r"\boxed{-.5}") == "-0.5"


def test_leading_dot_does_not_equal_integer():
    assert normalize_number(".5") != normalize_number("5")


def test_regular_decimals_unchanged():
    assert normalize_number("0.5") == "0.5"
    assert normalize_number("-2.25") == "-2.25"
    assert normalize_number("12") == "12"

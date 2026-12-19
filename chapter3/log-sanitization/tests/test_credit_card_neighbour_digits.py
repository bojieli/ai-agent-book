"""A card number next to other digits (expiry, order id, amount) must still be redacted."""
from regex_sanitizer import sanitize

VISA = "4111111111111111"
VISA_SPACED = "4111 1111 1111 1111"
MASTERCARD = "5500000000000004"


def test_card_followed_by_expiry_is_redacted():
    text, hits = sanitize(f"card {VISA_SPACED} 12/26 cvv 123")
    assert VISA_SPACED not in text
    assert text == "card [REDACTED_CREDIT_CARD] 12/26 cvv 123"
    assert [h["value"] for h in hits] == [VISA_SPACED]


def test_card_preceded_by_a_number_is_redacted():
    text, hits = sanitize(f"order 99 {VISA}")
    assert text == "order 99 [REDACTED_CREDIT_CARD]"
    assert [h["category"] for h in hits] == ["credit_card"]


def test_card_followed_by_a_number_keeps_the_separator():
    text, _ = sanitize(f"pay {VISA} 12345")
    assert text == "pay [REDACTED_CREDIT_CARD] 12345"


def test_two_cards_in_a_row_are_both_redacted():
    text, hits = sanitize(f"cards: {VISA} {MASTERCARD}")
    assert text == "cards: [REDACTED_CREDIT_CARD] [REDACTED_CREDIT_CARD]"
    assert [h["value"] for h in hits] == [VISA, MASTERCARD]


def test_hyphenated_card_after_a_date_is_redacted():
    text, _ = sanitize("2026-12-31 4111-1111-1111-1111 ok")
    assert text == "2026-12-31 [REDACTED_CREDIT_CARD] ok"


def test_non_luhn_number_is_left_alone():
    text, hits = sanitize("order 4111111111111112 shipped")
    assert text == "order 4111111111111112 shipped"
    assert hits == []


def test_amex_grouping_before_an_expiry_is_redacted():
    text, _ = sanitize("card 3782 822463 10005 12/26")
    assert text == "card [REDACTED_CREDIT_CARD] 12/26"


def test_plain_numbers_that_pass_luhn_when_joined_are_left_alone():
    # "4111 111 111 1111 11" passes Luhn once joined, but is not how a card is written.
    line = "latency ms: 10 4111 111 111 1111 11 7"
    text, hits = sanitize(line)
    assert text == line
    assert hits == []

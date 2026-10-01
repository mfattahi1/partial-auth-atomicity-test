from partial_auth_atomicity_test import interpret_atomicity, parse_int


def test_parse_int_hex_and_decimal():
    assert parse_int("0x123") == 0x123
    assert parse_int("291") == 291


def test_negative_result_is_pass():
    assert interpret_atomicity("NEGATIVE: SecurityAccessDenied").startswith("PASS")


def test_positive_result_requires_review():
    assert interpret_atomicity("POSITIVE").startswith("REVIEW")


def test_dry_run_is_not_executed():
    assert interpret_atomicity("DRY_RUN").startswith("NOT_EXECUTED")

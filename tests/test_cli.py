import pytest

from pdf3text.cli import parse_tricks
from pdf3text.tricks import DEFAULT_TRICKS


def test_parse_tricks_all_none_and_named() -> None:
    assert parse_tricks("all") == DEFAULT_TRICKS
    assert parse_tricks("none") == ()
    assert parse_tricks("ligatures, diacritics") == ("ligatures", "diacritics")


def test_parse_tricks_rejects_unknown() -> None:
    with pytest.raises(SystemExit):
        parse_tricks("ligatures,wat")

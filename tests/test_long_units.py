"""A time in weeks, months or years keeps its own unit."""
import pytest

from pytripsit._clean import clean_str, format_times, raw_text


@pytest.mark.parametrize("value", [
    "1 month", "2-3 months", "1 wk", "2 wks", "6 mo", "1 year", "2 yrs", "3w", "1y",
    "300 ms", "300ms", "1 fortnight", "2 nights", "1 night", "3 half-lives", "1 half-life",
    "1 decade", "2 semanas", "1 semana", "1-2 (days)", "45 (min)", "1 (month)"])
def test_a_long_time_gets_no_second_unit(value):
    assert format_times({"_unit": "hours", "value": value}) == (value, {})


@pytest.mark.parametrize("value, text", [
    ("20-30 (IV: 10 seconds)", "20-30 hours (IV: 10 seconds)"),
    ("4 (with food)", "4 hours (with food)"),
    ("4 w/ food", "4 w/ food hours"),
])
def test_a_number_before_a_remark_keeps_the_unit(value, text):
    assert format_times({"_unit": "hours", "value": value}) == (text, {})


@pytest.mark.parametrize("text, clean", [
    ("1\u00bd mg", "1 1/2 mg"), ("1 \u00bd mg", "1 1/2 mg"), ("\u00bd mg", "1/2 mg"),
    ("10\u2076 units", "10\u2076 units"), ("10\u207b\u2076 g", "10\u207b\u2076 g"),
    ("N\u2082O", "N2O"), ("cm\u00b3", "cm3"),
])
def test_no_digit_joins_another_number(text, clean):
    assert clean_str(text) == clean
    assert raw_text(text) == clean

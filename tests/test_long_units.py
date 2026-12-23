"""A time in weeks, months or years keeps its own unit."""
import signal
import time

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


@pytest.mark.parametrize("value", [
    "1-2 (d)", "1 quarter", "1 mnth", "1 minuto", "1-2 (variable)", "3 x", "2 (d.)"])
def test_an_unknown_word_is_taken_as_a_unit(value):
    assert format_times({"_unit": "hours", "value": value}) == (value, {})


@pytest.mark.parametrize("value, text", [
    ("1-2 (oral)", "1-2 hours (oral)"),
    ("1-2 (oral) 3-4 (IV)", "1-2 hours (oral) 3-4 hours (IV)"),
    ("1-2 (oral), 3-4 (insufflated)", "1-2 hours (oral), 3-4 hours (insufflated)"),
    ("1-2 (days) 3-4 (IV)", "1-2 (days) 3-4 hours (IV)"),
    ("1-2 (oral) 3-4 (d)", "1-2 hours (oral) 3-4 (d)"),
    ("4-6 (IV: 10 seconds) 8 (oral)", "4-6 hours (IV: 10 seconds) 8 hours (oral)"),
    ("1 to 2", "1 to 2 hours"),
    ("6 total", "6 total hours"),
])
def test_each_range_without_a_unit_gets_one(value, text):
    assert format_times({"_unit": "hours", "value": value}) == (text, {})


@pytest.mark.parametrize("value, text", [
    ("1 1/2 (oral)", "1 1/2 hours (oral)"),
    ("1\u00bd (oral)", "1 1/2 hours (oral)"),
    ("1/2 (oral)", "1/2 hours (oral)"),
    ("1,5 (oral)", "1,5 hours (oral)"),
    ("1/2-1 (oral) 3-4 (IV)", "1/2-1 hours (oral) 3-4 hours (IV)"),
    ("1\u00bd-2 (oral), 1,5-2,5 (IV)", "1 1/2-2 hours (oral), 1,5-2,5 hours (IV)"),
    ("1-1 1/2 (oral) / 2-3 (IV)", "1-1 1/2 hours (oral) / 2-3 hours (IV)"),
    ("1 to 2 (oral)", "1 to 2 hours (oral)"),
    ("1, 2 (oral)", "1, 2 hours (oral)"),
])
def test_a_fraction_or_a_decimal_is_one_number(value, text):
    assert format_times({"_unit": "hours", "value": value}) == (text, {})


@pytest.mark.parametrize("value", [
    "1" * 10000 + " (oral) x!", "1 " * 5000 + "(oral) !", "1," * 5000 + "(oral) !",
    "1-" * 5000 + "(oral", "1 (a) " * 1700 + "!"],
    ids=["digits", "spaces", "commas", "ranges", "brackets"])
def test_a_long_value_is_read_fast(value):
    def stop(*_):
        raise TimeoutError("the pattern backtracks")

    previous = signal.signal(signal.SIGALRM, stop)
    signal.alarm(5)  # a pattern that backtracks would never end
    start = time.perf_counter()
    try:
        format_times({"_unit": "hours", "value": value})
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    assert time.perf_counter() - start < 1

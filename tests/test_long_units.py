"""A time in weeks, months or years keeps its own unit."""
import pytest

from pytripsit._clean import format_times


@pytest.mark.parametrize("value", [
    "1 month", "2-3 months", "1 wk", "2 wks", "6 mo", "1 year", "2 yrs", "3w", "1y"])
def test_a_long_time_gets_no_second_unit(value):
    assert format_times({"_unit": "hours", "value": value}) == (value, {})


@pytest.mark.parametrize("value, text", [
    ("20-30 (IV: 10 seconds)", "20-30 hours (IV: 10 seconds)"),
    ("4 (with food)", "4 hours (with food)"),
])
def test_a_number_before_a_remark_keeps_the_unit(value, text):
    assert format_times({"_unit": "hours", "value": value}) == (text, {})

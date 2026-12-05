import csv

from smdr_server import FIELD_NAMES, convert_row_types
from sample_data import INTERNAL_LINE, OUTBOUND_LINE, make_line
from sample_data import SIMULATOR_FIELD_NAMES


def parse(line):
    row = next(csv.DictReader([line], fieldnames=FIELD_NAMES))
    return convert_row_types(row)


def test_listener_field_list_matches_simulator():
    # The simulator and the listener must agree on column order.
    assert SIMULATOR_FIELD_NAMES == FIELD_NAMES


def test_internal_call_types():
    rec = parse(INTERNAL_LINE)
    assert rec['call_start_time'] == '2026/12/05 09:00:00'
    assert rec['ring_time'] == 4
    assert rec['is_internal'] is True
    assert rec['continuation'] is False
    assert rec['call_id'] == 5001
    assert rec['party2_name'] == 'Bob Brown'


def test_empty_numeric_fields_become_none():
    rec = parse(INTERNAL_LINE)
    assert rec['call_charge'] is None
    assert rec['call_units'] is None
    assert rec['mark_up'] is None


def test_charge_is_parsed_as_float():
    rec = parse(OUTBOUND_LINE)
    assert rec['call_charge'] == 0.12
    assert rec['currency'] == 'USD'


def test_continuation_flag_is_parsed():
    rec = parse(make_line(continuation='1'))
    assert rec['continuation'] is True


def test_invalid_number_becomes_none_instead_of_raising():
    rec = parse(make_line(ring_time='abc'))
    assert rec['ring_time'] is None


def test_outbound_direction_is_kept():
    assert parse(OUTBOUND_LINE)['direction'] == 'O'

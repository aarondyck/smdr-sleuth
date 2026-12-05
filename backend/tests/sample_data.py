"""Hand-written SMDR lines used across the test suite."""
import os
import sys

# Make scripts/ importable so the simulator's field list can be checked.
_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_REPO, 'scripts'))

from smdr_simulator import FIELD_NAMES as SIMULATOR_FIELD_NAMES  # noqa: E402

# Defaults for a record. Tests override only the fields they care about, so
# column positions never have to be counted by hand.
_DEFAULTS = {
    'call_start_time': '2026/12/05 09:00:00',
    'connected_time': '00:01:30',
    'ring_time': '4',
    'caller': '201',
    'direction': 'I',
    'called_number': '202',
    'dialed_number': '202',
    'account_code': '',
    'is_internal': '1',
    'call_id': '5001',
    'continuation': '0',
    'party1_device': '201',
    'party1_name': 'Alice Adams',
    'party2_device': '202',
    'party2_name': 'Bob Brown',
    'hold_time': '0',
    'park_time': '0',
    'authorization_valid': '0',
    'authorization_code': '',
    'user_charged': '',
    'call_charge': '',
    'currency': '',
    'amount_at_last_user_change': '',
    'call_units': '',
    'units_at_last_user_change': '',
    'cost_per_unit': '',
    'mark_up': '',
    'external_targeting_cause': '0',
    'external_targeter_id': '',
    'external_targeted_number': '',
    'calling_party_server_ip': '10.0.0.5',
    'unique_call_id_caller': '5001',
    'called_party_server_ip': '10.0.0.5',
    'unique_call_id_called': '5001',
    'smdr_record_time': '2026/12/05 09:00:04',
    'caller_consent_directive': '',
    'calling_number_verification': '',
}


def make_line(**overrides):
    """Build one CSV line in listener column order."""
    unknown = set(overrides) - set(SIMULATOR_FIELD_NAMES)
    assert not unknown, f'unknown fields: {unknown}'
    values = dict(_DEFAULTS, **overrides)
    return ','.join(values[name] for name in SIMULATOR_FIELD_NAMES)


# Internal call 201 -> 202.
INTERNAL_LINE = make_line()
# Outbound external call from 202 with a charge.
OUTBOUND_LINE = make_line(
    call_start_time='2026/12/05 10:30:00', connected_time='00:05:00', ring_time='2',
    caller='202', direction='O', called_number='5551234567', dialed_number='5551234567',
    is_internal='0', call_id='5002', party1_device='202', party1_name='Bob Brown',
    party2_device='', party2_name='', call_charge='0.12', currency='USD',
    unique_call_id_caller='5002', unique_call_id_called='5002',
    smdr_record_time='2026/12/05 10:30:02',
)
# Continuation leg of the outbound call (same call_id).
CONTINUATION_LINE = make_line(
    call_start_time='2026/12/05 10:35:00', connected_time='00:02:00', ring_time='0',
    caller='202', direction='O', called_number='5551234567', dialed_number='5551234567',
    is_internal='0', call_id='5002', continuation='1', party1_device='202',
    party1_name='Bob Brown', party2_device='', party2_name='',
    unique_call_id_caller='5002', unique_call_id_called='5002',
    smdr_record_time='2026/12/05 10:35:00',
)
MALFORMED_LINE = 'this is not an smdr record'

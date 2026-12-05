"""
Send synthetic SMDR records to an SMDR Sleuth TCP listener.

Stands in for an Avaya IP Office during testing. Records are generated with
plausible values (internal and external calls, transfers, and
continuation legs that share a call_id). Each record is one CSV line ending
in CR LF, the terminator IP Office uses.

Examples:
    python scripts/smdr_simulator.py --host 127.0.0.1 --port 5000 --count 50
    python scripts/smdr_simulator.py --count 1 --print-only
"""
import argparse
import random
import socket
import time
from datetime import datetime, timedelta

# Same column order the listener uses (backend/smdr_server.py FIELD_NAMES).
FIELD_NAMES = [
    'call_start_time', 'connected_time', 'ring_time', 'caller', 'direction', 'called_number',
    'dialed_number', 'account_code', 'is_internal', 'call_id', 'continuation', 'party1_device',
    'party1_name', 'party2_device', 'party2_name', 'hold_time', 'park_time', 'authorization_valid',
    'authorization_code', 'user_charged', 'call_charge', 'currency', 'amount_at_last_user_change',
    'call_units', 'units_at_last_user_change', 'cost_per_unit', 'mark_up', 'external_targeting_cause',
    'external_targeter_id', 'external_targeted_number', 'calling_party_server_ip', 'unique_call_id_caller',
    'called_party_server_ip', 'unique_call_id_called', 'smdr_record_time', 'caller_consent_directive',
    'calling_number_verification'
]

EXTENSIONS = [('201', 'Alice Adams'), ('202', 'Bob Brown'), ('203', 'Carol Chen'),
              ('204', 'Dan Diaz'), ('205', 'Eve Evans')]
EXTERNAL = ['5551234567', '5559876543', '4165550100', '18005550199']
SERVER_IP = '10.0.0.5'


def make_record(rng, start, call_id):
    """Return one record as a dict keyed by FIELD_NAMES."""
    ext, name = rng.choice(EXTENSIONS)
    outbound = rng.random() < 0.5
    internal = (not outbound) and rng.random() < 0.5
    if internal:
        other, other_name = rng.choice([e for e in EXTENSIONS if e[0] != ext])
        number = other
    else:
        number = rng.choice(EXTERNAL)
        other_name = ''
    ring = rng.randint(0, 12)
    talk = rng.randint(0, 900)
    connected = start + timedelta(seconds=ring)
    rec = {
        'call_start_time': start.strftime('%Y/%m/%d %H:%M:%S'),
        'connected_time': f'{talk // 3600:02d}:{(talk % 3600) // 60:02d}:{talk % 60:02d}',
        'ring_time': str(ring),
        'caller': ext if outbound else number,
        'direction': 'O' if outbound else 'I',
        'called_number': number,
        'dialed_number': number,
        'account_code': '',
        'is_internal': '1' if internal else '0',
        'call_id': str(call_id),
        'continuation': '0',
        'party1_device': f'{ext}',
        'party1_name': name,
        'party2_device': other if internal else '',
        'party2_name': other_name,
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
        'calling_party_server_ip': SERVER_IP,
        'unique_call_id_caller': str(call_id),
        'called_party_server_ip': SERVER_IP,
        'unique_call_id_called': str(call_id),
        'smdr_record_time': connected.strftime('%Y/%m/%d %H:%M:%S'),
        'caller_consent_directive': '',
        'calling_number_verification': '',
    }
    return rec


def to_line(rec):
    # IP Office terminates each record with CR LF (0x0D 0x0A).
    return ','.join(rec[name] for name in FIELD_NAMES) + '\r\n'


def generate(count, seed=None, start=None, first_call_id=1000):
    rng = random.Random(seed)
    start = start or datetime.now().replace(microsecond=0) - timedelta(hours=1)
    lines = []
    t = start
    for i in range(count):
        t = t + timedelta(seconds=rng.randint(20, 300))
        lines.append(to_line(make_record(rng, t, first_call_id + i)))
    return lines


def send(lines, host, port, pause=0.0):
    with socket.create_connection((host, port), timeout=10) as sock:
        for line in lines:
            sock.sendall(line.encode('utf-8'))
            if pause:
                time.sleep(pause)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, default=5000)
    p.add_argument('--count', type=int, default=10)
    p.add_argument('--seed', type=int, default=None)
    p.add_argument('--first-call-id', type=int, default=1000)
    p.add_argument('--pause', type=float, default=0.0, help='seconds between records')
    p.add_argument('--print-only', action='store_true', help='print the lines instead of sending')
    args = p.parse_args()

    lines = generate(args.count, args.seed, first_call_id=args.first_call_id)
    if args.print_only:
        print(''.join(lines), end='')
        return
    send(lines, args.host, args.port, args.pause)
    print(f'Sent {len(lines)} records to {args.host}:{args.port}')


if __name__ == '__main__':
    main()

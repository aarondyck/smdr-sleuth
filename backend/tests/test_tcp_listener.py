"""
Tests for the TCP listener (smdr_server.handle_connection).

A socketpair stands in for an IP Office connection, so no port is opened
and the test does not depend on the host's network setup.
"""
import socket
import threading

from sqlalchemy.orm import sessionmaker

import smdr_server
from models import SMDRRecord
from sample_data import INTERNAL_LINE, OUTBOUND_LINE, CONTINUATION_LINE, MALFORMED_LINE, make_line


def run_listener(chunks):
    """Feed raw byte chunks to the handler, then close the connection."""
    server_side, client_side = socket.socketpair()
    worker = threading.Thread(target=smdr_server.handle_connection, args=(server_side, ('test', 0)))
    worker.start()
    for chunk in chunks:
        client_side.sendall(chunk)
    client_side.shutdown(socket.SHUT_WR)
    worker.join(timeout=10)
    client_side.close()
    assert not worker.is_alive()


def stored_records(engine):
    session = sessionmaker(bind=engine)()
    try:
        return session.query(SMDRRecord).order_by(SMDRRecord.id).all()
    finally:
        session.close()


def test_valid_records_are_stored(empty_db):
    run_listener([f'{INTERNAL_LINE}\n{OUTBOUND_LINE}\n{CONTINUATION_LINE}\n'.encode()])
    recs = stored_records(empty_db)
    assert len(recs) == 3
    assert [r.call_id for r in recs] == [5001, 5002, 5002]
    assert recs[2].continuation is True


def test_record_split_across_packets_is_stored_once(empty_db):
    data = f'{OUTBOUND_LINE}\n'.encode()
    run_listener([data[:40], data[40:]])
    recs = stored_records(empty_db)
    assert len(recs) == 1
    assert recs[0].call_id == 5002


def test_blank_lines_are_ignored(empty_db):
    run_listener([f'\n\n{INTERNAL_LINE}\n\n'.encode()])
    assert len(stored_records(empty_db)) == 1


def test_malformed_line_does_not_stop_later_records(empty_db):
    run_listener([f'{MALFORMED_LINE}\n{INTERNAL_LINE}\n'.encode()])
    recs = stored_records(empty_db)
    assert len(recs) == 1
    assert recs[0].call_id == 5001


def test_line_missing_required_fields_is_rejected_and_next_line_still_stored(empty_db):
    # Blank call_start_time and connected_time are NOT NULL in the schema.
    # The record must be dropped, and the connection must keep working.
    bad = make_line(call_start_time='', connected_time='', call_id='5999')
    run_listener([f'{bad}\n{OUTBOUND_LINE}\n'.encode()])
    recs = stored_records(empty_db)
    assert [r.call_id for r in recs] == [5002]


def test_non_utf8_bytes_do_not_crash_the_listener(empty_db):
    bad = b'\xff\xfe garbage\n' + INTERNAL_LINE.encode() + b'\n'
    run_listener([bad])
    assert len(stored_records(empty_db)) == 1


def test_simulator_lines_round_trip_through_listener(empty_db):
    lines = [make_line(call_id=str(7000 + i), unique_call_id_caller=str(7000 + i),
                       unique_call_id_called=str(7000 + i)) for i in range(25)]
    run_listener([('\n'.join(lines) + '\n').encode()])
    assert len(stored_records(empty_db)) == 25


def test_crlf_line_endings_are_handled(empty_db):
    # IP Office terminates records with CR LF. The CR must not end up in the
    # last column (calling_number_verification).
    run_listener([f'{INTERNAL_LINE}\r\n{OUTBOUND_LINE}\r\n'.encode()])
    recs = stored_records(empty_db)
    assert len(recs) == 2
    assert all('\r' not in (r.calling_number_verification or '') for r in recs)


def test_older_firmware_record_with_fewer_fields_is_stored(empty_db):
    # Newer fields are appended at the end, so an older record may stop early.
    # Missing trailing fields are fine; the record must still be stored.
    legacy = ','.join(make_line().split(',')[:30])
    run_listener([f'{legacy}\r\n'.encode()])
    recs = stored_records(empty_db)
    assert len(recs) == 1
    assert recs[0].calling_number_verification is None

import csv

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from api import app
from models import SMDRRecord
from smdr_server import convert_row_types, FIELD_NAMES
from sample_data import INTERNAL_LINE, OUTBOUND_LINE, CONTINUATION_LINE, make_line

client = TestClient(app)


def seed(engine, lines):
    session = sessionmaker(bind=engine)()
    for line in lines:
        row = next(csv.DictReader([line], fieldnames=FIELD_NAMES))
        session.add(SMDRRecord(**convert_row_types(row)))
    session.commit()
    session.close()


def seed_standard(engine):
    seed(engine, [INTERNAL_LINE, OUTBOUND_LINE, CONTINUATION_LINE])


def test_records_returns_all_rows(empty_db):
    seed_standard(empty_db)
    r = client.get('/records', params={'limit': 100})
    assert r.status_code == 200
    assert len(r.json()) == 3


def test_records_filter_by_direction(empty_db):
    seed_standard(empty_db)
    r = client.get('/records', params={'direction': 'O'})
    assert {x['direction'] for x in r.json()} == {'O'}
    assert len(r.json()) == 2


def test_records_filter_by_call_id(empty_db):
    seed_standard(empty_db)
    r = client.get('/records', params={'call_id': 5001})
    assert [x['call_id'] for x in r.json()] == [5001]


def test_records_caller_is_substring_match(empty_db):
    seed_standard(empty_db)
    r = client.get('/records', params={'caller': '202'})
    assert all('202' in x['caller'] for x in r.json())
    assert len(r.json()) >= 2


def test_records_pagination(empty_db):
    seed(empty_db, [make_line(call_id=str(9000 + i), unique_call_id_caller=str(9000 + i),
                              unique_call_id_called=str(9000 + i)) for i in range(10)])
    page1 = client.get('/records', params={'limit': 4, 'offset': 0, 'sort_order': 'asc'}).json()
    page2 = client.get('/records', params={'limit': 4, 'offset': 4, 'sort_order': 'asc'}).json()
    assert len(page1) == 4 and len(page2) == 4
    assert {x['id'] for x in page1}.isdisjoint({x['id'] for x in page2})


def test_records_sort_descending_by_start_time(empty_db):
    seed_standard(empty_db)
    times = [x['call_start_time'] for x in client.get('/records').json()]
    assert times == sorted(times, reverse=True)


def test_records_time_window(empty_db):
    seed_standard(empty_db)
    r = client.get('/records', params={'start_time': '2026/12/05 10:00:00',
                                       'end_time': '2026/12/05 11:00:00'})
    assert len(r.json()) == 2
    assert all(x['call_start_time'] >= '2026/12/05 10:00:00' for x in r.json())


def test_calls_groups_legs_by_call_id(empty_db):
    seed_standard(empty_db)
    calls = client.get('/calls', params={'limit': 100}).json()
    by_id = {c['call_id']: c for c in calls}
    assert len(calls) == 2, 'one entry per call_id, not per record'
    assert len(by_id[5002]['legs']) == 2
    assert len(by_id[5001]['legs']) == 1


def test_calls_has_no_duplicate_call_ids(empty_db):
    seed_standard(empty_db)
    ids = [c['call_id'] for c in client.get('/calls', params={'limit': 100}).json()]
    assert len(ids) == len(set(ids))


def test_limit_out_of_range_is_rejected(empty_db):
    assert client.get('/records', params={'limit': 0}).status_code == 422
    assert client.get('/calls', params={'limit': 5000}).status_code == 422

"""ingest.py imports a CSV file of SMDR records (manual bulk import)."""
import csv

from sqlalchemy.orm import sessionmaker

from ingest import ingest_csv
from models import SMDRRecord
from sample_data import INTERNAL_LINE, OUTBOUND_LINE


def test_ingest_csv_stores_all_rows(empty_db, tmp_path):
    path = tmp_path / 'export.csv'
    path.write_text(INTERNAL_LINE + '\n' + OUTBOUND_LINE + '\n', encoding='utf-8')
    ingest_csv(str(path))
    session = sessionmaker(bind=empty_db)()
    try:
        assert session.query(SMDRRecord).count() == 2
    finally:
        session.close()

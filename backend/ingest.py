"""
Import SMDR records from a CSV file, one record per line.

Usage: python ingest.py <smdr_csv_file>

Uses the same column order and type conversions as the TCP listener
(smdr_parser.py), so an exported file loads the same way a live feed does.
Blank lines are skipped. A line that cannot be stored is reported and
skipped, and the rest of the file is still imported.
"""
import csv
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import DB_URL
from models import SMDRRecord
from smdr_parser import FIELD_NAMES, convert_row_types

engine = create_engine(DB_URL)
Session = sessionmaker(bind=engine)


def ingest_csv(csv_file_path):
    stored = 0
    skipped = 0
    session = Session()
    try:
        with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
            for line_no, row in enumerate(csv.DictReader(csvfile, fieldnames=FIELD_NAMES), start=1):
                if not any(v for v in row.values()):
                    continue  # blank line
                try:
                    session.add(SMDRRecord(**convert_row_types(row)))
                    session.commit()
                    stored += 1
                except Exception as e:
                    session.rollback()
                    skipped += 1
                    print(f"Line {line_no}: not stored ({e})")
    finally:
        session.close()
    print(f"Ingested {stored} records from {csv_file_path} ({skipped} skipped)")
    return stored


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python ingest.py <smdr_csv_file>")
        sys.exit(1)
    ingest_csv(sys.argv[1])

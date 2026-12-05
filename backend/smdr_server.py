import socket
import csv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import SMDRRecord, Base
from config import DB_URL

engine = create_engine(DB_URL)
Session = sessionmaker(bind=engine)

LISTEN_IP = '0.0.0.0'  # Listen on all interfaces
LISTEN_PORT = 5000      # Change to your configured SMDR port
BUFFER_SIZE = 4096


# Field names and expected types for conversion
from smdr_parser import FIELD_NAMES, FIELD_TYPES, convert_row_types

def handle_connection(conn, addr):
    print(f"Connection from {addr}")
    session = Session()
    buffer = ''
    record_count = 0
    error_count = 0
    try:
        while True:
            data = conn.recv(BUFFER_SIZE)
            if not data:
                break
            buffer += data.decode('utf-8', errors='replace')
            while '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                if line.strip():
                    try:
                        reader = csv.DictReader([line], fieldnames=FIELD_NAMES)
                        for row in reader:
                            converted_row = convert_row_types(row)
                            record = SMDRRecord(**converted_row)
                            session.add(record)
                            try:
                                session.commit()
                                print(f"Record committed for {addr}.")
                            except Exception as commit_err:
                                session.rollback()
                                error_count += 1
                                print(f"Database error for {addr}: {commit_err}. Rolled back transaction.")
                            record_count += 1
                    except Exception as parse_err:
                        error_count += 1
                        print(f"Malformed record from {addr}: {line}\nError: {parse_err}")
    except Exception as e:
        print(f"Error handling connection from {addr}: {e}")
    finally:
        conn.close()


def start_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((LISTEN_IP, LISTEN_PORT))
        s.listen()
        print(f"SMDR server listening on {LISTEN_IP}:{LISTEN_PORT}")
        while True:
            conn, addr = s.accept()
            handle_connection(conn, addr)

if __name__ == "__main__":
    start_server()

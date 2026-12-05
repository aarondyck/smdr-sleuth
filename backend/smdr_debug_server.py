import socket
import csv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import SMDRRecord, Base
from config import DB_URL

engine = create_engine(DB_URL)
Session = sessionmaker(bind=engine)

LISTEN_IP = '0.0.0.0'
LISTEN_PORT = 5000
BUFFER_SIZE = 4096

from smdr_parser import FIELD_NAMES, FIELD_TYPES, convert_row_types

def handle_connection(conn, addr):
    print(f"Connection from {addr}")
    session = Session()
    print("Session created.")
    buffer = ''
    record_count = 0
    error_count = 0
    try:
        print("Entering main receive loop.")
        while True:
            print("Waiting to receive data...")
            data = conn.recv(BUFFER_SIZE)
            print(f"Received data: {data}")
            if not data:
                print("No more data, breaking loop.")
                break
            buffer += data.decode('utf-8', errors='replace')
            print(f"Buffer updated: {buffer}")
            while '\n' in buffer:
                print("Newline found in buffer, splitting line.")
                line, buffer = buffer.split('\n', 1)
                print(f"Processing line: {line}")
                if line.strip():
                    print(f"Raw line received: {line}")
                    try:
                        print("Parsing CSV line...")
                        reader = csv.DictReader([line], fieldnames=FIELD_NAMES)
                        for row in reader:
                            print(f"Parsed row: {row}")
                            converted_row = convert_row_types(row)
                            print(f"Converted row: {converted_row}")
                            try:
                                print("Attempting to create SMDRRecord instance...")
                                record = SMDRRecord(**converted_row)
                                print("SMDRRecord instance created successfully.")
                                session.add(record)
                                print("Record added to session.")
                                try:
                                    print("Committing session...")
                                    session.commit()
                                    print("Session committed successfully.")
                                except Exception as commit_err:
                                    print(f"Error committing session: {commit_err}")
                                record_count += 1
                            except Exception as e:
                                print(f"Error creating SMDRRecord: {e}")
                    except Exception as parse_err:
                        error_count += 1
                        print(f"Malformed record from {addr}: {line}\nError: {parse_err}")
        print("Exiting receive loop, attempting to commit session.")
        try:
            print("Committing records to database...")
            session.commit()
            print(f"Records committed for {addr}: {record_count} records, {error_count} errors.")
        except Exception as db_err:
            print(f"Database error for {addr}: {db_err}. Rolling back session.")
            session.rollback()
    except Exception as e:
        print(f"Error handling connection from {addr}: {e}")
    finally:
        print("Closing connection.")
        conn.close()

def start_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((LISTEN_IP, LISTEN_PORT))
        s.listen()
        print(f"SMDR debug server listening on {LISTEN_IP}:{LISTEN_PORT}")
        while True:
            conn, addr = s.accept()
            handle_connection(conn, addr)

if __name__ == "__main__":
    start_server()

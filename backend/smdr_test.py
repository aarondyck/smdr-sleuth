import csv
from models import SMDRRecord

from smdr_parser import FIELD_NAMES, FIELD_TYPES, convert_row_types

def debug_parse_smdr_line(line):
    print("Raw line:", line)
    reader = csv.DictReader([line], fieldnames=FIELD_NAMES)
    for row in reader:
        print("Parsed row:", row)
        converted_row = convert_row_types(row)
        print("Converted row:", converted_row)
        try:
            record = SMDRRecord(**converted_row)
            print("SMDRRecord instance created successfully.")
        except Exception as e:
            print(f"Error creating SMDRRecord: {e}")

if __name__ == "__main__":
    print("Paste an SMDR record line and press Enter (Ctrl+D to exit):")
    try:
        while True:
            line = input()
            debug_parse_smdr_line(line)
    except EOFError:
        print("Exiting.")

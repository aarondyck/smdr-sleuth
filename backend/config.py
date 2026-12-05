"""
Central configuration for SMDR Sleuth.

Every module that touches the database imports DB_URL from here, so the
server, API, importer, and init script always open the same file regardless
of the working directory.

SMDR_DATA_DIR sets where smdr.db lives. The default is a 'data' folder next
to this file. The Docker image sets SMDR_DATA_DIR=/app/data and mounts a
volume there so records survive container recreation.
"""
import os

_default_data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
DATA_DIR = os.path.abspath(os.environ.get('SMDR_DATA_DIR', _default_data_dir))
os.makedirs(DATA_DIR, exist_ok=True)

DB_PATH = os.path.join(DATA_DIR, 'smdr.db')
DB_URL = f'sqlite:///{DB_PATH}'

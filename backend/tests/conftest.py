"""
Shared test setup.

Every test run uses its own temporary data directory, so the real database
in backend/data (or the Docker volume) is never touched. SMDR_DATA_DIR must
be set before config.py is imported, which is why it happens at module
level here rather than in a fixture.
"""
import os
import tempfile

_TEST_DATA_DIR = tempfile.mkdtemp(prefix='smdr-test-')
os.environ['SMDR_DATA_DIR'] = _TEST_DATA_DIR

import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402

from config import DB_URL  # noqa: E402
from models import Base  # noqa: E402


@pytest.fixture()
def empty_db():
    """Give each test a fresh, empty schema."""
    engine = create_engine(DB_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()

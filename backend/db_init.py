from sqlalchemy import create_engine
from models import Base
from config import DB_URL, DB_PATH

def init_db():
    engine = create_engine(DB_URL)
    Base.metadata.create_all(engine)
    print(f"Database initialized at {DB_PATH}")

if __name__ == "__main__":
    init_db()

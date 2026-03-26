from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import DB_PATH
from models import Base, StatsDB

# Create SQLite database engine
engine = create_engine(
    f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    # Initialize stats if not present
    stats = db.query(StatsDB).first()
    if not stats:
        new_stats = StatsDB(total_downloads=0, total_requests=0, total_bandwidth_mb=0.0)
        db.add(new_stats)
        db.commit()
    db.close()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

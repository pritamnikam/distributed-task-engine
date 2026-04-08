from sqlalchemy import create_engine
# Add sessionmaker here
from sqlalchemy.orm import sessionmaker 
from .config import settings
from .models import Base

engine = create_engine(settings.DATABASE_URL)
# Now this will work
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)
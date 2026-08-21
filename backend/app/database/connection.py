import os
import socket
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "postgresql://echoloop:echoloop@localhost:5432/echoloop")
    # Handle host resolution when running locally vs inside docker network
    if "@db:" in url or "://db:" in url:
        try:
            socket.gethostbyname("db")
        except (socket.gaierror, OSError):
            url = url.replace("@db:", "@localhost:").replace("://db:", "://localhost:")
    return url

DATABASE_URL = get_database_url()

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """Dependency for obtaining a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

import os
import socket
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

def get_database_url() -> str:
    if os.getenv("TESTING") == "1":
        return "sqlite:///./test.db"
    url = os.getenv("DATABASE_URL", "postgresql://echoloop:echoloop@localhost:5432/echoloop")
    # Handle host resolution when running locally vs inside docker network
    if "@db:" in url or "://db:" in url:
        try:
            socket.gethostbyname("db")
        except (socket.gaierror, OSError):
            url = url.replace("@db:", "@localhost:").replace("://db:", "://localhost:")
    return url

DATABASE_URL = get_database_url()

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# If using SQLite, automatically create all tables
if DATABASE_URL.startswith("sqlite"):
    try:
        from app.models.call import Call
        from app.models.failure import Failure, RootCause, DigitalTwin
        from app.models.test import TestCase, TestRun, Evaluation
        from app.models.model_version import ModelVersion
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        import sys
        print(f"Error creating sqlite tables: {e}", file=sys.stderr)

def get_db():
    """Dependency for obtaining a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

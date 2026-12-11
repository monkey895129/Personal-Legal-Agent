"""
SQLite database connection management.

DB path resolves relative to the project root (four levels up from this file),
so both tests (using in-memory) and runtime use a consistent location.
"""

from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from legal_agent.database.models import Base


def get_engine(db_url: str | None = None) -> Engine:
    """
    Create and return a SQLAlchemy Engine.

    If db_url is None, uses SQLite at <project_root>/data/legal_agent.db.
    Pass "sqlite:///:memory:" for in-memory testing.
    """
    if db_url is None:
        # Resolve relative to project root (src/legal_agent/database/ → ../../..)
        project_root = Path(__file__).parent.parent.parent.parent
        data_dir = project_root / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        db_url = f"sqlite:///{data_dir / 'legal_agent.db'}"
    return create_engine(db_url, echo=False)


def init_db(engine: Engine) -> None:
    """Create all tables defined in the ORM models."""
    Base.metadata.create_all(engine)


@contextmanager
def get_session(engine: Engine) -> Generator[Session, None, None]:
    """
    Context manager that yields a SQLAlchemy Session.

    Rolls back on exception; always closes the session.
    """
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

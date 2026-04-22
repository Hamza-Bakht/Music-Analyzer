"""PostgreSQL connectivity via SQLAlchemy 2.x.

Why this file exists
--------------------
HTTP handlers should not open database connections by hand on every request. Instead,
SQLAlchemy manages a *connection pool*: reusable TCP connections to PostgreSQL that are
checked out for a request and returned afterward.

This module centralizes:
- engine creation (pool + dialect configuration),
- session factory creation,
- a FastAPI dependency that yields a short-lived ``Session`` per request.

Style note
----------
We use the synchronous engine/session API for clarity. FastAPI can still run async route
functions; the session work happens in a thread pool if you later choose async routes
that call sync code, or you can migrate this module to ``AsyncSession`` when you are
ready for fully async database access.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for ORM models.

    All table models should inherit from ``Base`` so SQLAlchemy registers them with the
    same ``MetaData`` object (a registry of tables and columns). Concrete models live in
    the ``app.models`` package; Alembic imports that package to build migrations.
    """

    pass


settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=settings.debug,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session for one request, then close it.

    FastAPI calls dependencies before your route runs, and runs the code after ``yield``
    when the response is finished (even if an error occurs). That pattern guarantees the
    session is closed and the connection is returned to the pool.
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

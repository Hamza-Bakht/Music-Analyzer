"""Alembic runtime environment.

What this file does
-------------------
When you run ``alembic upgrade head`` (or ``revision --autogenerate``), Alembic imports
this module. The functions below tell Alembic:

- which SQLAlchemy ``MetaData`` to diff against the live database, and
- how to open a database connection for applying migrations.

Keeping the URL out of ``alembic.ini`` avoids duplicating secrets: we reuse the same
``DATABASE_URL`` validation as the FastAPI app via ``get_settings()``.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings
from app.core.database import Base

# Import the models package for side effects: each model module registers tables on
# ``Base.metadata`` when imported.
import app.models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_database_url() -> str:
    """Return the sync SQLAlchemy URL used by both the app and migrations."""

    return get_settings().database_url


def run_migrations_offline() -> None:
    """Generate SQL to stdout without opening a socket (some CI / packaging flows).

    Offline mode is less common for local development, but Alembic supports it for
    environments where you cannot connect to the real database.
    """

    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect to Postgres and apply (or autogenerate) migrations."""

    connectable = create_engine(get_database_url(), poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

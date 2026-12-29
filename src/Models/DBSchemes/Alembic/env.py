from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
# Import every model module so target_metadata is complete; importing
# only base left most tables invisible to autogenerate/check.
import pkgutil

import src.Models.DBSchemes.Schemes as _schemes

for _module in pkgutil.iter_modules(_schemes.__path__):
    __import__(f"src.Models.DBSchemes.Schemes.{_module.name}")

from src.Models.DBSchemes.Schemes.base import BaseModel

target_metadata = BaseModel.metadata

# Load application settings so migrations use the same DB credentials
try:
    # import here to avoid heavy imports earlier
    from src.Helpers.config import get_settings

    settings = get_settings()

    # Build a sync URL for Alembic (alembic runs synchronously). If the
    # application uses asyncpg (postgresql+asyncpg) for runtime, Alembic
    # should still use a sync driver (psycopg2) for migrations.
    sync_url = (
        f"postgresql+psycopg2://{settings.POSTGRES_USERNAME}:"
        f"{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_HOST}:"
        f"{settings.POSTGRES_PORT}/{settings.POSTGRES_MAIN_DATABASE}"
    )

    # Override the url from alembic.ini with our computed one
    config.set_main_option("sqlalchemy.url", sync_url)
except Exception:
    # If settings cannot be loaded (for some edge cases), fall back to
    # the URL already present in alembic.ini
    pass

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

"""Checks that the migrations in src/dooz/migrations match the models."""

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext

from dooz.db import MIGRATIONS, Base, make_engine, migrate


def test_migrations_create_the_schema_of_the_models(tmp_path: Path) -> None:
    # Fails when a model changed without a migration. Fix it with:
    #   uv run alembic revision --autogenerate -m "<what changed>"
    engine = make_engine(f"sqlite:///{tmp_path / 'dooz.db'}")
    migrate(engine)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert diff == []


def test_migrations_can_be_downgraded_and_reapplied(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 'dooz.db'}")
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        command.downgrade(config, "base")
        command.upgrade(config, "head")


def test_migrate_is_idempotent(tmp_path: Path) -> None:
    engine = make_engine(f"sqlite:///{tmp_path / 'dooz.db'}")
    migrate(engine)
    migrate(engine)

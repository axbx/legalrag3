from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


CORE_TABLES = {"alembic_version", "users", "workspaces", "matters", "documents", "audit_events"}


def test_migrations_upgrade_and_downgrade_cleanly(tmp_path) -> None:
    database_path = tmp_path / "migration-test.db"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path}")

    command.upgrade(config, "head")
    engine = create_engine(f"sqlite:///{database_path}")
    assert CORE_TABLES == set(inspect(engine).get_table_names())
    engine.dispose()

    command.downgrade(config, "base")
    engine = create_engine(f"sqlite:///{database_path}")
    assert inspect(engine).get_table_names() == ["alembic_version"]
    engine.dispose()

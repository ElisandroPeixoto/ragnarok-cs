"""Columns added to tables that already exist (create_all only creates missing tables). Run at startup and by the seed,
on SQLite and on the hosted Postgres: each one is only added when it is missing."""
from sqlalchemy import inspect

ADDED_COLUMNS = {
    "characters": {
        "gender": "VARCHAR(10) NOT NULL DEFAULT 'male'",
        "hair": "INTEGER NOT NULL DEFAULT 1",
        "sitting_since": "DOUBLE PRECISION",
    },
}


def add_missing_columns(connection) -> None:
    """`connection` is a synchronous SQLAlchemy connection (use AsyncConnection.run_sync)"""
    inspector = inspect(connection)
    for table, columns in ADDED_COLUMNS.items():
        if not inspector.has_table(table):
            continue
        existing = {column["name"] for column in inspector.get_columns(table)}
        for name, definition in columns.items():
            if name not in existing:
                connection.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")

import sqlite3
from contextlib import closing
from pathlib import Path


def init_db(database_path):
    """Cria as tabelas iniciais sem apagar dados existentes."""
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(schema)

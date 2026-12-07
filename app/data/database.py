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


def verificar_banco(database_path):
    """Verifica a leitura das tabelas sem criar um banco ausente."""
    uri = Path(database_path).resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        for tabela in ("Produtos", "Aproveitamentos", "Usuarios", "Sessoes", "TentativasLogin"):
            connection.execute(f"SELECT 1 FROM {tabela} LIMIT 1").fetchone()

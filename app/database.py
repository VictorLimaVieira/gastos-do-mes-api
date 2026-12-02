import os
import sqlite3
from pathlib import Path
from typing import Generator

DEFAULT_DATABASE_PATH = Path(__file__).resolve().parents[1] / "data" / "gastos.db"


def open_database() -> sqlite3.Connection:
    database_path = Path(os.getenv("DATABASE_PATH", DEFAULT_DATABASE_PATH))
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_connection() -> Generator[sqlite3.Connection, None, None]:
    connection = open_database()
    try:
        yield connection
    finally:
        connection.close()


def initialize_database() -> None:
    connection = open_database()
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                spent_on TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_transactions_spent_on
            ON transactions (spent_on DESC);
            """
        )
        connection.commit()
    finally:
        connection.close()

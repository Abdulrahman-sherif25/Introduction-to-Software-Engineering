import os
import sqlite3
import threading

from flask import current_app, has_app_context
from werkzeug.security import generate_password_hash

import config


def resolve_database_path(database_path=None):
    if database_path:
        return database_path
    if has_app_context():
        return current_app.config.get("DATABASE_PATH", config.DATABASE_PATH)
    return config.DATABASE_PATH


class DatabaseManager:
    """Thread-safe Singleton coordinating SQLite connections and schema setup."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized_paths = set()
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    @classmethod
    def reset_instance(cls):
        with cls._lock:
            cls._instance = None

    def connect(self, database_path=None):
        path = resolve_database_path(database_path)
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self, database_path=None, schema_path=None, seed_path=None, force=False):
        db_path = resolve_database_path(database_path)
        schema = schema_path or (
            current_app.config.get("SCHEMA_PATH", config.SCHEMA_PATH)
            if has_app_context()
            else config.SCHEMA_PATH
        )
        seed = seed_path or (
            current_app.config.get("SEED_PATH", config.SEED_PATH)
            if has_app_context()
            else config.SEED_PATH
        )
        # Re-run DDL if the file was deleted or force is requested.
        if not force and db_path in self._initialized_paths and os.path.exists(db_path):
            return

        folder = os.path.dirname(db_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        connection = self.connect(db_path)
        try:
            run_sql_file(connection, schema)
            user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if user_count == 0:
                run_sql_file(connection, seed)
                set_seed_passwords(connection)
            connection.commit()
            self._initialized_paths.add(db_path)
        finally:
            connection.close()


def get_connection(database_path=None):
    return DatabaseManager.get_instance().connect(database_path)


def run_sql_file(connection, path):
    with open(path, "r", encoding="utf-8") as sql_file:
        sql = sql_file.read()
    connection.executescript(sql)


def set_seed_passwords(connection):
    admin_password = generate_password_hash("Admin123")
    student_password = generate_password_hash("Student123")
    connection.execute(
        "UPDATE users SET password_hash = ? WHERE email = ?",
        (admin_password, "admin@test.com"),
    )
    connection.execute(
        "UPDATE users SET password_hash = ? WHERE email = ?",
        (student_password, "student@test.com"),
    )


def init_db(database_path=None, schema_path=None, seed_path=None):
    DatabaseManager.get_instance().initialize(
        database_path=database_path,
        schema_path=schema_path,
        seed_path=seed_path,
        force=True,
    )

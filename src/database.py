import os
import sqlite3

from flask import current_app, has_app_context
from werkzeug.security import generate_password_hash

import config


def resolve_database_path(database_path=None):
    if database_path:
        return database_path
    if has_app_context():
        return current_app.config.get("DATABASE_PATH", config.DATABASE_PATH)
    return config.DATABASE_PATH


def get_connection(database_path=None):
    path = resolve_database_path(database_path)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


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
    db_path = resolve_database_path(database_path)
    schema = schema_path or (current_app.config.get("SCHEMA_PATH", config.SCHEMA_PATH) if has_app_context() else config.SCHEMA_PATH)
    seed = seed_path or (current_app.config.get("SEED_PATH", config.SEED_PATH) if has_app_context() else config.SEED_PATH)

    folder = os.path.dirname(db_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    connection = get_connection(db_path)
    try:
        run_sql_file(connection, schema)
        user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            run_sql_file(connection, seed)
            set_seed_passwords(connection)
        connection.commit()
    finally:
        connection.close()

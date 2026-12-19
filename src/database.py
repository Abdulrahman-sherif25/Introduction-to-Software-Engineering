import os
import sqlite3

from werkzeug.security import generate_password_hash

from config import DATABASE_PATH, SCHEMA_PATH, SEED_PATH


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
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


def init_db():
    folder = os.path.dirname(DATABASE_PATH)
    os.makedirs(folder, exist_ok=True)
    connection = get_connection()
    try:
        run_sql_file(connection, SCHEMA_PATH)
        user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            run_sql_file(connection, SEED_PATH)
            set_seed_passwords(connection)
        connection.commit()
    finally:
        connection.close()

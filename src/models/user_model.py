from werkzeug.security import check_password_hash, generate_password_hash

from database import get_connection


def create_user(full_name, email, password, role):
    connection = get_connection()
    password_hash = generate_password_hash(password)
    cursor = connection.execute(
        "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (full_name, email, password_hash, role),
    )
    user_id = cursor.lastrowid
    connection.execute(
        "INSERT INTO student_profiles (user_id) VALUES (?)",
        (user_id,),
    )
    connection.commit()
    connection.close()
    return user_id


def find_user_by_email(email):
    connection = get_connection()
    user = connection.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,),
    ).fetchone()
    connection.close()
    return user


def get_user_by_id(user_id):
    connection = get_connection()
    user = connection.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    connection.close()
    return user


def verify_password(user, password):
    return check_password_hash(user["password_hash"], password)


def create_profile(user_id):
    connection = get_connection()
    connection.execute(
        "INSERT OR IGNORE INTO student_profiles (user_id) VALUES (?)",
        (user_id,),
    )
    connection.commit()
    connection.close()


def get_profile(user_id):
    connection = get_connection()
    profile = connection.execute(
        "SELECT * FROM student_profiles WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    connection.close()
    return profile


def update_profile(user_id, full_name, student_number, program, level):
    connection = get_connection()
    connection.execute(
        "UPDATE users SET full_name = ? WHERE id = ?",
        (full_name, user_id),
    )
    connection.execute(
        "UPDATE student_profiles SET student_number = ?, program = ?, level = ? WHERE user_id = ?",
        (student_number, program, level, user_id),
    )
    connection.commit()
    connection.close()

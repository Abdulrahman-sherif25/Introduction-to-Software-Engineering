from database import get_connection


def get_all_courses(search_text, credit_hours):
    connection = get_connection()
    sql = "SELECT * FROM courses WHERE is_active = 1"
    params = []
    if search_text != "":
        sql = sql + " AND (code LIKE ? OR title LIKE ?)"
        params.append("%" + search_text + "%")
        params.append("%" + search_text + "%")
    if credit_hours != "":
        sql = sql + " AND credit_hours = ?"
        params.append(credit_hours)
    sql = sql + " ORDER BY code"
    courses = connection.execute(sql, params).fetchall()
    connection.close()
    return courses


def get_all_courses_for_admin():
    connection = get_connection()
    courses = connection.execute(
        "SELECT * FROM courses ORDER BY code"
    ).fetchall()
    connection.close()
    return courses


def get_course_by_id(course_id):
    connection = get_connection()
    course = connection.execute(
        "SELECT * FROM courses WHERE id = ?",
        (course_id,),
    ).fetchone()
    connection.close()
    return course


def find_course_by_code(code):
    connection = get_connection()
    course = connection.execute(
        "SELECT * FROM courses WHERE UPPER(code) = ?",
        (code.upper(),),
    ).fetchone()
    connection.close()
    return course


def create_course(code, title, description, credit_hours):
    connection = get_connection()
    cursor = connection.execute(
        "INSERT INTO courses (code, title, description, credit_hours, is_active) VALUES (?, ?, ?, ?, 1)",
        (code, title, description, credit_hours),
    )
    course_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return course_id


def update_course(course_id, code, title, description, credit_hours):
    connection = get_connection()
    connection.execute(
        "UPDATE courses SET code = ?, title = ?, description = ?, credit_hours = ? WHERE id = ?",
        (code, title, description, credit_hours, course_id),
    )
    connection.commit()
    connection.close()


def set_course_active(course_id, is_active):
    connection = get_connection()
    connection.execute(
        "UPDATE courses SET is_active = ? WHERE id = ?",
        (is_active, course_id),
    )
    connection.commit()
    connection.close()


def get_credit_hours():
    connection = get_connection()
    values = connection.execute(
        "SELECT DISTINCT credit_hours FROM courses WHERE is_active = 1 ORDER BY credit_hours"
    ).fetchall()
    connection.close()
    return values

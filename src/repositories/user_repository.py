from contextlib import contextmanager

from werkzeug.security import check_password_hash, generate_password_hash

from database import get_connection


class UserRepository:
    def __init__(self, connection=None):
        self._external_connection = connection

    @contextmanager
    def _connection(self):
        if self._external_connection is not None:
            yield self._external_connection
            return
        conn = get_connection()
        try:
            yield conn
        finally:
            conn.close()

    def create_user(self, full_name, email, password, role="student"):
        password_hash = generate_password_hash(password)
        with self._connection() as conn:
            cursor = conn.execute(
                "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (full_name, email, password_hash, role),
            )
            user_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO student_profiles (user_id) VALUES (?)",
                (user_id,),
            )
            conn.commit()
            return user_id

    def find_by_email(self, email):
        with self._connection() as conn:
            return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    def get_by_id(self, user_id):
        with self._connection() as conn:
            return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    @staticmethod
    def verify_password(user, password):
        return check_password_hash(user["password_hash"], password)

    def ensure_profile(self, user_id):
        with self._connection() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO student_profiles (user_id) VALUES (?)",
                (user_id,),
            )
            conn.commit()

    def get_profile(self, user_id):
        with self._connection() as conn:
            return conn.execute(
                "SELECT * FROM student_profiles WHERE user_id = ?",
                (user_id,),
            ).fetchone()

    def update_profile(self, user_id, full_name, student_number, program, level):
        with self._connection() as conn:
            conn.execute(
                "UPDATE users SET full_name = ? WHERE id = ?",
                (full_name, user_id),
            )
            conn.execute(
                "UPDATE student_profiles SET student_number = ?, program = ?, level = ? WHERE user_id = ?",
                (student_number, program, level, user_id),
            )
            conn.commit()

    def get_academic_records(self, student_id, term_filter=""):
        query = """
            SELECT ar.course_id, ar.term, ar.credits_earned, ar.grade_letter,
                   ar.grade_points, c.code, c.title
            FROM academic_records ar
            JOIN courses c ON c.id = ar.course_id
            WHERE ar.student_id = ?
        """
        params = [student_id]
        if term_filter:
            query += " AND ar.term = ?"
            params.append(term_filter)
        query += " ORDER BY ar.term DESC, c.code ASC"
        with self._connection() as conn:
            return [dict(row) for row in conn.execute(query, params).fetchall()]

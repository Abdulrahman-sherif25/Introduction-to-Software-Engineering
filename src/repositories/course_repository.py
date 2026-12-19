from contextlib import contextmanager

from database import get_connection


class CourseRepository:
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

    def list_active(self, search_text="", credit_hours="", department=""):
        sql = "SELECT * FROM courses WHERE is_active = 1"
        params = []
        if search_text:
            sql += " AND (code LIKE ? OR title LIKE ?)"
            like = f"%{search_text}%"
            params.extend([like, like])
        if credit_hours:
            sql += " AND credit_hours = ?"
            params.append(credit_hours)
        if department:
            sql += " AND UPPER(code) LIKE ?"
            params.append(f"{department.upper()} %")
        sql += " ORDER BY code"
        with self._connection() as conn:
            return conn.execute(sql, params).fetchall()

    def list_for_admin(self):
        with self._connection() as conn:
            return conn.execute("SELECT * FROM courses ORDER BY code").fetchall()

    def get_by_id(self, course_id):
        with self._connection() as conn:
            return conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()

    def find_by_code(self, code):
        with self._connection() as conn:
            return conn.execute(
                "SELECT * FROM courses WHERE UPPER(code) = ?",
                (code.upper(),),
            ).fetchone()

    def create(self, code, title, description, credit_hours):
        with self._connection() as conn:
            cursor = conn.execute(
                "INSERT INTO courses (code, title, description, credit_hours, is_active) VALUES (?, ?, ?, ?, 1)",
                (code, title, description, credit_hours),
            )
            conn.commit()
            return cursor.lastrowid

    def update(self, course_id, code, title, description, credit_hours):
        with self._connection() as conn:
            conn.execute(
                "UPDATE courses SET code = ?, title = ?, description = ?, credit_hours = ? WHERE id = ?",
                (code, title, description, credit_hours, course_id),
            )
            conn.commit()

    def set_active(self, course_id, is_active):
        with self._connection() as conn:
            conn.execute(
                "UPDATE courses SET is_active = ? WHERE id = ?",
                (is_active, course_id),
            )
            conn.commit()

    def list_credit_hours(self):
        with self._connection() as conn:
            return conn.execute(
                "SELECT DISTINCT credit_hours FROM courses WHERE is_active = 1 ORDER BY credit_hours"
            ).fetchall()

    def get_prerequisites_for_course(self, course_id):
        with self._connection() as conn:
            return conn.execute(
                """
                SELECT p.prerequisite_course_id, p.min_grade, c.code, c.title
                FROM prerequisites p
                JOIN courses c ON c.id = p.prerequisite_course_id
                WHERE p.course_id = ?
                """,
                (course_id,),
            ).fetchall()

    def get_all_prerequisite_edges(self):
        with self._connection() as conn:
            return conn.execute(
                "SELECT course_id, prerequisite_course_id FROM prerequisites"
            ).fetchall()

    def add_prerequisite(self, course_id, prerequisite_course_id, min_grade=None):
        with self._connection() as conn:
            conn.execute(
                "INSERT INTO prerequisites (course_id, prerequisite_course_id, min_grade) VALUES (?, ?, ?)",
                (course_id, prerequisite_course_id, min_grade),
            )
            conn.commit()

    def list_departments(self):
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT code FROM courses WHERE is_active = 1 ORDER BY code"
            ).fetchall()
        departments = sorted({row["code"].split()[0].upper() for row in rows if row["code"]})
        return departments

    def add_to_wishlist(self, student_id, course_id):
        with self._connection() as conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO wishlists (student_id, course_id) VALUES (?, ?)",
                (student_id, course_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def remove_from_wishlist(self, student_id, course_id):
        with self._connection() as conn:
            cursor = conn.execute(
                "DELETE FROM wishlists WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def list_wishlist_for_student(self, student_id):
        with self._connection() as conn:
            return conn.execute(
                """
                SELECT c.*, w.created_at AS bookmarked_at
                FROM wishlists w
                JOIN courses c ON c.id = w.course_id
                WHERE w.student_id = ?
                ORDER BY c.code
                """,
                (student_id,),
            ).fetchall()

    def is_wishlisted(self, student_id, course_id):
        with self._connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM wishlists WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
            return row is not None

from contextlib import contextmanager

from database import get_connection


class PlanRepository:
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

    def get_for_student(self, student_id):
        with self._connection() as conn:
            return conn.execute(
                "SELECT * FROM semester_plans WHERE student_id = ? ORDER BY id LIMIT 1",
                (student_id,),
            ).fetchone()

    def get_for_student_by_id(self, plan_id, student_id):
        with self._connection() as conn:
            return conn.execute(
                "SELECT * FROM semester_plans WHERE id = ? AND student_id = ?",
                (plan_id, student_id),
            ).fetchone()

    def create(self, student_id, name="My Plan", semester="Fall 2026"):
        with self._connection() as conn:
            cursor = conn.execute(
                "INSERT INTO semester_plans (student_id, name, semester) VALUES (?, ?, ?)",
                (student_id, name, semester),
            )
            conn.commit()
            return cursor.lastrowid

    def get_or_create(self, student_id):
        plan = self.get_for_student(student_id)
        if plan is None:
            self.create(student_id)
            plan = self.get_for_student(student_id)
        return plan

    def section_is_in_plan(self, plan_id, section_id):
        with self._connection() as conn:
            found = conn.execute(
                "SELECT id FROM plan_sections WHERE plan_id = ? AND section_id = ?",
                (plan_id, section_id),
            ).fetchone()
            return found is not None

    def course_is_in_plan(self, plan_id, course_id):
        with self._connection() as conn:
            found = conn.execute(
                """
                SELECT 1 FROM plan_sections ps
                JOIN sections existing ON existing.id = ps.section_id
                WHERE ps.plan_id = ? AND existing.course_id = ?
                """,
                (plan_id, course_id),
            ).fetchone()
            return found is not None

    def add_section(self, plan_id, section_id):
        if self.section_is_in_plan(plan_id, section_id):
            return False
        with self._connection() as conn:
            conn.execute(
                "INSERT INTO plan_sections (plan_id, section_id) VALUES (?, ?)",
                (plan_id, section_id),
            )
            conn.commit()
            return True

    def remove_section(self, plan_id, section_id):
        with self._connection() as conn:
            conn.execute(
                "DELETE FROM plan_sections WHERE plan_id = ? AND section_id = ?",
                (plan_id, section_id),
            )
            conn.commit()

    def get_plan_sections(self, plan_id):
        with self._connection() as conn:
            return conn.execute(
                "SELECT plan_sections.id AS plan_section_id, sections.id AS section_id, "
                "sections.section_code, sections.semester, sections.room, "
                "courses.code, courses.title, courses.credit_hours, "
                "GROUP_CONCAT(meetings.day || ' ' || meetings.start_time || ' - ' || meetings.end_time, ', ') AS meeting_text "
                "FROM plan_sections "
                "JOIN sections ON sections.id = plan_sections.section_id "
                "JOIN courses ON courses.id = sections.course_id "
                "LEFT JOIN meetings ON meetings.section_id = sections.id "
                "WHERE plan_sections.plan_id = ? "
                "GROUP BY plan_sections.id "
                "ORDER BY courses.code",
                (plan_id,),
            ).fetchall()

    def get_plan_meetings(self, plan_id):
        with self._connection() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT m.day, m.start_time, m.end_time, s.id AS section_id,
                           s.section_code, s.room, c.code AS course_code,
                           c.title AS course_title, c.credit_hours
                    FROM plan_sections ps
                    JOIN sections s ON s.id = ps.section_id
                    JOIN courses c ON c.id = s.course_id
                    JOIN meetings m ON m.section_id = s.id
                    WHERE ps.plan_id = ?
                    """,
                    (plan_id,),
                ).fetchall()
            ]

    def get_total_credits(self, plan_id):
        with self._connection() as conn:
            row = conn.execute(
                "SELECT COALESCE(SUM(courses.credit_hours), 0) AS total "
                "FROM plan_sections "
                "JOIN sections ON sections.id = plan_sections.section_id "
                "JOIN courses ON courses.id = sections.course_id "
                "WHERE plan_sections.plan_id = ?",
                (plan_id,),
            ).fetchone()
            return row["total"]

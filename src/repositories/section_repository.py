from contextlib import contextmanager

from database import get_connection


class SectionRepository:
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

    def list_for_course(self, course_id):
        with self._connection() as conn:
            return conn.execute(
                "SELECT sections.*, "
                "sections.capacity - (SELECT COUNT(*) FROM plan_sections WHERE plan_sections.section_id = sections.id) AS seats_left, "
                "GROUP_CONCAT(meetings.day || ' ' || meetings.start_time || ' - ' || meetings.end_time, ', ') AS meeting_text "
                "FROM sections LEFT JOIN meetings ON meetings.section_id = sections.id "
                "WHERE sections.course_id = ? "
                "GROUP BY sections.id "
                "ORDER BY sections.section_code",
                (course_id,),
            ).fetchall()

    def list_all(self):
        with self._connection() as conn:
            return conn.execute(
                "SELECT sections.*, courses.code AS course_code, courses.title AS course_title, "
                "GROUP_CONCAT(meetings.day || ' ' || meetings.start_time || ' - ' || meetings.end_time, ', ') AS meeting_text "
                "FROM sections "
                "JOIN courses ON courses.id = sections.course_id "
                "LEFT JOIN meetings ON meetings.section_id = sections.id "
                "GROUP BY sections.id "
                "ORDER BY courses.code, sections.section_code"
            ).fetchall()

    def list_by_semester(self, semester):
        with self._connection() as conn:
            return conn.execute(
                """
                SELECT s.id, s.section_code, c.code AS course_code, s.capacity
                FROM sections s
                JOIN courses c ON c.id = s.course_id
                WHERE s.semester = ?
                """,
                (semester,),
            ).fetchall()

    def get_by_id(self, section_id):
        with self._connection() as conn:
            return conn.execute("SELECT * FROM sections WHERE id = ?", (section_id,)).fetchone()

    def get_details(self, section_id):
        with self._connection() as conn:
            return conn.execute(
                "SELECT sections.*, courses.code AS course_code, courses.title AS course_title, "
                "meetings.day, meetings.start_time, meetings.end_time "
                "FROM sections "
                "JOIN courses ON courses.id = sections.course_id "
                "LEFT JOIN meetings ON meetings.section_id = sections.id "
                "WHERE sections.id = ? "
                "LIMIT 1",
                (section_id,),
            ).fetchone()

    def get_meetings(self, section_id):
        with self._connection() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    "SELECT m.day, m.start_time, m.end_time, s.id AS section_id, "
                    "s.section_code, c.code AS course_code "
                    "FROM meetings m "
                    "JOIN sections s ON s.id = m.section_id "
                    "JOIN courses c ON c.id = s.course_id "
                    "WHERE m.section_id = ?",
                    (section_id,),
                ).fetchall()
            ]

    def count_enrolled(self, section_id):
        with self._connection() as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM plan_sections WHERE section_id = ?",
                (section_id,),
            ).fetchone()[0]

    def create(self, course_id, section_code, semester, day, start_time, end_time, capacity, room):
        with self._connection() as conn:
            cursor = conn.execute(
                "INSERT INTO sections (course_id, section_code, semester, capacity, room) VALUES (?, ?, ?, ?, ?)",
                (course_id, section_code, semester, capacity, room),
            )
            section_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (?, ?, ?, ?)",
                (section_id, day, start_time, end_time),
            )
            conn.commit()
            return section_id

    def update(self, section_id, course_id, section_code, semester, day, start_time, end_time, capacity, room):
        with self._connection() as conn:
            conn.execute(
                "UPDATE sections SET course_id = ?, section_code = ?, semester = ?, capacity = ?, room = ? WHERE id = ?",
                (course_id, section_code, semester, capacity, room, section_id),
            )
            conn.execute("DELETE FROM meetings WHERE section_id = ?", (section_id,))
            conn.execute(
                "INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (?, ?, ?, ?)",
                (section_id, day, start_time, end_time),
            )
            conn.commit()

    def publish_semester(self, semester):
        with self._connection() as conn:
            conn.execute(
                "UPDATE sections SET is_published = 1 WHERE semester = ?",
                (semester,),
            )
            conn.commit()

    def get_utilization_summary(self):
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT s.id, c.code AS course_code, c.title AS course_title,
                       s.section_code, s.semester, s.capacity, s.is_published,
                       COUNT(ps.id) AS enrolled
                FROM sections s
                JOIN courses c ON c.id = s.course_id
                LEFT JOIN plan_sections ps ON ps.section_id = s.id
                GROUP BY s.id
                ORDER BY s.semester, c.code, s.section_code
                """
            ).fetchall()
        summary_rows = []
        total_capacity = 0
        total_enrolled = 0
        published_count = 0
        for row in rows:
            cap = int(row["capacity"])
            enrolled = int(row["enrolled"])
            pct = round((enrolled / cap) * 100.0, 1) if cap > 0 else 0.0
            total_capacity += cap
            total_enrolled += enrolled
            if row["is_published"]:
                published_count += 1
            item = dict(row)
            item["utilization_pct"] = pct
            item["seats_left"] = max(0, cap - enrolled)
            summary_rows.append(item)
        overall_pct = round((total_enrolled / total_capacity) * 100.0, 1) if total_capacity > 0 else 0.0
        return {
            "sections": summary_rows,
            "total_sections": len(summary_rows),
            "published_sections": published_count,
            "total_capacity": total_capacity,
            "total_enrolled": total_enrolled,
            "overall_utilization_pct": overall_pct,
        }

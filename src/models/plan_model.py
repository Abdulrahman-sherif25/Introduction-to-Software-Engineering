from database import get_connection


def get_plan_for_student(student_id):
    connection = get_connection()
    plan = connection.execute(
        "SELECT * FROM semester_plans WHERE student_id = ? ORDER BY id LIMIT 1",
        (student_id,),
    ).fetchone()
    connection.close()
    return plan


def create_plan(student_id):
    connection = get_connection()
    cursor = connection.execute(
        "INSERT INTO semester_plans (student_id, name, semester) VALUES (?, ?, ?)",
        (student_id, "My Plan", "Fall 2026"),
    )
    plan_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return plan_id


def get_or_create_plan(student_id):
    plan = get_plan_for_student(student_id)
    if plan is None:
        create_plan(student_id)
        plan = get_plan_for_student(student_id)
    return plan


def section_is_in_plan(plan_id, section_id):
    connection = get_connection()
    found = connection.execute(
        "SELECT id FROM plan_sections WHERE plan_id = ? AND section_id = ?",
        (plan_id, section_id),
    ).fetchone()
    connection.close()
    return found is not None


def add_section_to_plan(plan_id, section_id):
    if section_is_in_plan(plan_id, section_id):
        return False
    connection = get_connection()
    connection.execute(
        "INSERT INTO plan_sections (plan_id, section_id) VALUES (?, ?)",
        (plan_id, section_id),
    )
    connection.commit()
    connection.close()
    return True


def remove_section_from_plan(plan_id, section_id):
    connection = get_connection()
    connection.execute(
        "DELETE FROM plan_sections WHERE plan_id = ? AND section_id = ?",
        (plan_id, section_id),
    )
    connection.commit()
    connection.close()


def get_plan_sections(plan_id):
    connection = get_connection()
    sections = connection.execute(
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
    connection.close()
    return sections


def get_total_credits(plan_id):
    connection = get_connection()
    row = connection.execute(
        "SELECT COALESCE(SUM(courses.credit_hours), 0) AS total "
        "FROM plan_sections "
        "JOIN sections ON sections.id = plan_sections.section_id "
        "JOIN courses ON courses.id = sections.course_id "
        "WHERE plan_sections.plan_id = ?",
        (plan_id,),
    ).fetchone()
    connection.close()
    return row["total"]

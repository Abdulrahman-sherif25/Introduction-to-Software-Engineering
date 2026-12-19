from database import get_connection


def get_sections_for_course(course_id):
    connection = get_connection()
    sections = connection.execute(
        "SELECT sections.*, "
        "sections.capacity - (SELECT COUNT(*) FROM plan_sections WHERE plan_sections.section_id = sections.id) AS seats_left, "
        "GROUP_CONCAT(meetings.day || ' ' || meetings.start_time || ' - ' || meetings.end_time, ', ') AS meeting_text "
        "FROM sections LEFT JOIN meetings ON meetings.section_id = sections.id "
        "WHERE sections.course_id = ? "
        "GROUP BY sections.id "
        "ORDER BY sections.section_code",
        (course_id,),
    ).fetchall()
    connection.close()
    return sections


def get_all_sections():
    connection = get_connection()
    sections = connection.execute(
        "SELECT sections.*, courses.code AS course_code, courses.title AS course_title, "
        "GROUP_CONCAT(meetings.day || ' ' || meetings.start_time || ' - ' || meetings.end_time, ', ') AS meeting_text "
        "FROM sections "
        "JOIN courses ON courses.id = sections.course_id "
        "LEFT JOIN meetings ON meetings.section_id = sections.id "
        "GROUP BY sections.id "
        "ORDER BY courses.code, sections.section_code",
    ).fetchall()
    connection.close()
    return sections


def get_section_by_id(section_id):
    connection = get_connection()
    section = connection.execute(
        "SELECT * FROM sections WHERE id = ?",
        (section_id,),
    ).fetchone()
    connection.close()
    return section


def get_section_details(section_id):
    connection = get_connection()
    section = connection.execute(
        "SELECT sections.*, courses.code AS course_code, courses.title AS course_title, "
        "meetings.day, meetings.start_time, meetings.end_time "
        "FROM sections "
        "JOIN courses ON courses.id = sections.course_id "
        "LEFT JOIN meetings ON meetings.section_id = sections.id "
        "WHERE sections.id = ? "
        "LIMIT 1",
        (section_id,),
    ).fetchone()
    connection.close()
    return section


def create_section(course_id, section_code, semester, day, start_time, end_time, capacity, room):
    connection = get_connection()
    cursor = connection.execute(
        "INSERT INTO sections (course_id, section_code, semester, capacity, room) VALUES (?, ?, ?, ?, ?)",
        (course_id, section_code, semester, capacity, room),
    )
    section_id = cursor.lastrowid
    connection.execute(
        "INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (?, ?, ?, ?)",
        (section_id, day, start_time, end_time),
    )
    connection.commit()
    connection.close()
    return section_id


def update_section(section_id, course_id, section_code, semester, day, start_time, end_time, capacity, room):
    connection = get_connection()
    connection.execute(
        "UPDATE sections SET course_id = ?, section_code = ?, semester = ?, capacity = ?, room = ? WHERE id = ?",
        (course_id, section_code, semester, capacity, room, section_id),
    )
    connection.execute(
        "DELETE FROM meetings WHERE section_id = ?",
        (section_id,),
    )
    connection.execute(
        "INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (?, ?, ?, ?)",
        (section_id, day, start_time, end_time),
    )
    connection.commit()
    connection.close()

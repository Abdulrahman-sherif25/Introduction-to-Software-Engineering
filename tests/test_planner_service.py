import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from repositories import CourseRepository, SectionRepository, UserRepository
from services.planner_service import (
    build_weekly_timetable,
    calculate_gpa,
    check_section_capacity,
    detect_timetable_conflicts,
    has_prerequisite_cycle,
    intervals_overlap,
    parse_time_to_minutes,
    validate_prerequisites,
    validate_semester_publication,
)


def make_memory_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE courses (id INTEGER PRIMARY KEY, code TEXT, title TEXT, credit_hours INTEGER, is_active INTEGER DEFAULT 1);
        CREATE TABLE prerequisites (id INTEGER PRIMARY KEY AUTOINCREMENT, course_id INTEGER, prerequisite_course_id INTEGER, min_grade TEXT);
        CREATE TABLE academic_records (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, course_id INTEGER, term TEXT, credits_earned INTEGER, grade_letter TEXT, grade_points REAL);
        CREATE TABLE sections (id INTEGER PRIMARY KEY, course_id INTEGER, section_code TEXT, semester TEXT, capacity INTEGER, is_published INTEGER DEFAULT 0);
        CREATE TABLE meetings (id INTEGER PRIMARY KEY AUTOINCREMENT, section_id INTEGER, day TEXT, start_time TEXT, end_time TEXT);
        CREATE TABLE plan_sections (id INTEGER PRIMARY KEY AUTOINCREMENT, plan_id INTEGER, section_id INTEGER);
        """
    )
    return conn


def test_parse_time_to_minutes():
    assert parse_time_to_minutes("09:30") == 570


def test_intervals_overlap_true():
    assert intervals_overlap("09:00", "10:30", "10:00", "11:00") is True


def test_intervals_overlap_adjacent_false():
    assert intervals_overlap("09:00", "10:30", "10:30", "12:00") is False


def test_detect_timetable_conflicts():
    meetings = [
        {"section_id": 1, "section_code": "01", "course_code": "CSAI 201", "day": "Monday", "start_time": "09:00", "end_time": "10:30"},
        {"section_id": 2, "section_code": "01", "course_code": "MATH 205", "day": "Monday", "start_time": "10:00", "end_time": "11:30"},
    ]
    conflicts = detect_timetable_conflicts(meetings)
    assert len(conflicts) == 1
    assert conflicts[0]["overlap"] == "10:00 - 10:30"


def test_build_weekly_timetable_sorted():
    meetings = [
        {"section_id": 1, "day": "Monday", "start_time": "11:00", "end_time": "12:00"},
        {"section_id": 2, "day": "Monday", "start_time": "08:30", "end_time": "09:30"},
    ]
    grid = build_weekly_timetable(meetings)
    assert [m["section_id"] for m in grid["Monday"]] == [2, 1]


def test_calculate_gpa_weighted():
    gpa, credits = calculate_gpa(
        [
            {"credits_earned": 3, "grade_points": 4.0},
            {"credits_earned": 3, "grade_points": 3.0},
        ]
    )
    assert gpa == 3.5
    assert credits == 6


def test_calculate_gpa_zero_credits_no_division_by_zero():
    gpa, credits = calculate_gpa([])
    assert gpa is None
    assert credits == 0


def test_check_section_capacity_full():
    with make_memory_db() as conn:
        conn.execute("INSERT INTO sections VALUES (1, 1, '01', 'Fall 2026', 1, 1)")
        conn.execute("INSERT INTO plan_sections (plan_id, section_id) VALUES (1, 1)")
        ok, enrolled, cap = check_section_capacity(SectionRepository(conn), 1)
    conn.close()
    assert ok is False and enrolled == 1 and cap == 1


@pytest.fixture
def mem_conn():
    conn = make_memory_db()
    try:
        yield conn
    finally:
        conn.close()


def test_validate_prerequisites_missing(mem_conn):
    mem_conn.executemany("INSERT INTO courses VALUES (?, ?, ?, ?, 1)", [(1, "CSAI 201", "DS", 3), (2, "CSAI 203", "SE", 3)])
    mem_conn.execute("INSERT INTO prerequisites (course_id, prerequisite_course_id, min_grade) VALUES (2, 1, 'C')")
    missing = validate_prerequisites(CourseRepository(mem_conn), UserRepository(mem_conn), student_id=1, course_id=2)
    assert len(missing) == 1


def test_validate_prerequisites_satisfied_with_min_grade(mem_conn):
    mem_conn.executemany("INSERT INTO courses VALUES (?, ?, ?, ?, 1)", [(1, "CSAI 201", "DS", 3), (2, "CSAI 203", "SE", 3)])
    mem_conn.execute("INSERT INTO prerequisites (course_id, prerequisite_course_id, min_grade) VALUES (2, 1, 'C')")
    mem_conn.execute("INSERT INTO academic_records (student_id, course_id, term, credits_earned, grade_letter, grade_points) VALUES (1, 1, 'Spring 2026', 3, 'B', 3.0)")
    assert validate_prerequisites(CourseRepository(mem_conn), UserRepository(mem_conn), student_id=1, course_id=2) == []


def test_has_prerequisite_cycle_self_and_indirect(mem_conn):
    repo = CourseRepository(mem_conn)
    assert has_prerequisite_cycle(repo, 1, 1) is True
    mem_conn.execute("INSERT INTO prerequisites (course_id, prerequisite_course_id, min_grade) VALUES (2, 1, NULL)")
    assert has_prerequisite_cycle(repo, 1, 2) is True


def test_validate_semester_publication_catches_missing_meetings(mem_conn):
    mem_conn.execute("INSERT INTO courses VALUES (1, 'CSAI 201', 'DS', 3, 1)")
    mem_conn.execute("INSERT INTO sections VALUES (1, 1, '01', 'Fall 2026', 30, 0)")
    issues = validate_semester_publication(SectionRepository(mem_conn), "Fall 2026")
    assert len(issues) == 1


@pytest.mark.parametrize("bad_time", ["25:00", "12:60", "not-a-time", "1230"])
def test_parse_time_to_minutes_rejects_invalid_values(bad_time):
    with pytest.raises(ValueError):
        parse_time_to_minutes(bad_time)


def test_detect_timetable_conflicts_numeric_hour_comparison():
    meetings = [
        {"section_id": 1, "section_code": "01", "course_code": "CSAI 201", "day": "Monday", "start_time": "9:00", "end_time": "10:45"},
        {"section_id": 2, "section_code": "01", "course_code": "MATH 205", "day": "Monday", "start_time": "10:00", "end_time": "11:30"},
    ]
    conflicts = detect_timetable_conflicts(meetings)
    assert len(conflicts) == 1
    assert conflicts[0]["overlap"] == "10:00 - 10:45"


def test_detect_timetable_conflicts_ignores_same_section_and_different_days():
    meetings = [
        {"section_id": 1, "day": "Monday", "start_time": "09:00", "end_time": "10:30"},
        {"section_id": 1, "day": "Monday", "start_time": "09:00", "end_time": "10:30"},
        {"section_id": 2, "day": "Tuesday", "start_time": "09:00", "end_time": "10:30"},
    ]
    assert detect_timetable_conflicts(meetings) == []


def test_check_section_capacity_missing_and_available(mem_conn):
    repo = SectionRepository(mem_conn)
    assert check_section_capacity(repo, 999) == (False, 0, 0)
    mem_conn.execute("INSERT INTO sections VALUES (1, 1, '01', 'Fall 2026', 2, 1)")
    mem_conn.execute("INSERT INTO plan_sections (plan_id, section_id) VALUES (1, 1)")
    assert check_section_capacity(repo, 1) == (True, 1, 2)


def test_validate_prerequisites_rejects_failing_grade_without_min_grade(mem_conn):
    mem_conn.executemany("INSERT INTO courses VALUES (?, ?, ?, ?, 1)", [(1, "CSAI 201", "DS", 3), (2, "CSAI 203", "SE", 3)])
    mem_conn.execute("INSERT INTO prerequisites (course_id, prerequisite_course_id, min_grade) VALUES (2, 1, NULL)")
    mem_conn.execute(
        "INSERT INTO academic_records (student_id, course_id, term, credits_earned, grade_letter, grade_points) "
        "VALUES (1, 1, 'Spring 2026', 0, 'F', 0.0)"
    )
    missing = validate_prerequisites(CourseRepository(mem_conn), UserRepository(mem_conn), student_id=1, course_id=2)
    assert len(missing) == 1
    assert "CSAI 201" in missing[0]


def test_validate_prerequisites_rejects_below_minimum_grade(mem_conn):
    mem_conn.executemany("INSERT INTO courses VALUES (?, ?, ?, ?, 1)", [(1, "CSAI 201", "DS", 3), (2, "CSAI 203", "SE", 3)])
    mem_conn.execute("INSERT INTO prerequisites (course_id, prerequisite_course_id, min_grade) VALUES (2, 1, 'C')")
    mem_conn.execute(
        "INSERT INTO academic_records (student_id, course_id, term, credits_earned, grade_letter, grade_points) "
        "VALUES (1, 1, 'Spring 2026', 3, 'D', 1.0)"
    )
    missing = validate_prerequisites(CourseRepository(mem_conn), UserRepository(mem_conn), student_id=1, course_id=2)
    assert missing == ["CSAI 201 - requires minimum grade C"]


def test_validate_semester_publication_catches_non_positive_capacity(mem_conn):
    mem_conn.execute("INSERT INTO courses VALUES (1, 'CSAI 201', 'DS', 3, 1)")
    mem_conn.execute("INSERT INTO sections VALUES (1, 1, '01', 'Fall 2026', 0, 0)")
    mem_conn.execute("INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (1, 'Monday', '09:00', '10:00')")
    issues = validate_semester_publication(SectionRepository(mem_conn), "Fall 2026")
    assert issues == ["CSAI 201 section 01: capacity must be positive"]

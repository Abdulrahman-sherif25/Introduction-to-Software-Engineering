"""End-to-end Flask test_client integration suite covering controllers and repositories."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app import create_app
from database import get_connection


def make_app(tmp_path):
    return create_app("testing", test_config={"DATABASE_PATH": str(tmp_path / "integration.db")})


def login(client, email, password):
    return client.post("/login", data={"email": email, "password": password}, follow_redirects=True)


def test_auth_register_login_logout_and_validation(tmp_path):
    client = make_app(tmp_path).test_client()

    assert client.get("/register").status_code == 200
    assert "All fields are required." in client.post("/register", data={}).get_data(as_text=True)
    assert "valid email" in client.post(
        "/register",
        data={"full_name": "Ali", "email": "bad-email", "password": "Password123"},
    ).get_data(as_text=True)
    assert "at least 8 characters" in client.post(
        "/register",
        data={"full_name": "Ali", "email": "ali@zewail.edu", "password": "short"},
    ).get_data(as_text=True)

    ok_reg = client.post(
        "/register",
        data={"full_name": "Ali Hassan", "email": "ali@zewail.edu", "password": "Password123"},
        follow_redirects=True,
    )
    assert "Account created. Please log in." in ok_reg.get_data(as_text=True)

    dup = client.post(
        "/register",
        data={"full_name": "Ali", "email": "ali@zewail.edu", "password": "Password123"},
    )
    assert "already used" in dup.get_data(as_text=True)

    bad_login = client.post("/login", data={"email": "ali@zewail.edu", "password": "wrong"})
    assert "Invalid email or password." in bad_login.get_data(as_text=True)

    logged_in = login(client, "ali@zewail.edu", "Password123")
    assert "Welcome back, Ali Hassan." in logged_in.get_data(as_text=True)
    assert client.get("/", follow_redirects=False).headers["Location"].endswith("/catalog")

    logged_out = client.get("/logout", follow_redirects=True)
    assert "signed out" in logged_out.get_data(as_text=True)


def test_profile_view_and_update_flow(tmp_path):
    client = make_app(tmp_path).test_client()
    login(client, "student@test.com", "Student123")

    assert client.get("/profile").status_code == 200
    missing_name = client.post("/profile", data={"full_name": ""})
    assert "Full name is required." in missing_name.get_data(as_text=True)

    updated = client.post(
        "/profile",
        data={
            "full_name": "Updated Student",
            "student_number": "20259999",
            "program": "CSAI",
            "level": "3",
        },
        follow_redirects=True,
    )
    html = updated.get_data(as_text=True)
    assert "Profile updated." in html
    assert "20259999" in html


def test_catalog_course_detail_and_plan_lifecycle(tmp_path):
    client = make_app(tmp_path).test_client()
    login(client, "student@test.com", "Student123")

    catalog_html = client.get("/catalog?q=Data&credits=3").get_data(as_text=True)
    assert "CSAI 201" in catalog_html

    missing_course = client.get("/course/9999", follow_redirects=True)
    assert "Course not found." in missing_course.get_data(as_text=True)

    detail_html = client.get("/course/1").get_data(as_text=True)
    assert "Data Structures" in detail_html

    assert client.post("/plan/add/9999", follow_redirects=True).status_code == 200
    add_ok = client.post("/plan/add/1", follow_redirects=True)
    assert "Section added to your plan." in add_ok.get_data(as_text=True)
    assert "CSAI 201" in add_ok.get_data(as_text=True)

    dup_add = client.post("/plan/add/1", follow_redirects=True)
    assert "already in your plan" in dup_add.get_data(as_text=True)

    rem_ok = client.post("/plan/remove/1", follow_redirects=True)
    assert "Section removed from your plan." in rem_ok.get_data(as_text=True)


def test_admin_course_and_section_crud_flow(tmp_path):
    client = make_app(tmp_path).test_client()
    login(client, "admin@test.com", "Admin123")

    # Students cannot use plan/wishlist routes when logged in as admin.
    assert "Only students" in client.get("/plan", follow_redirects=True).get_data(as_text=True)
    assert "Only students" in client.get("/wishlist", follow_redirects=True).get_data(as_text=True)

    # Course CRUD & validation
    assert client.get("/admin/courses/new").status_code == 200
    assert "required" in client.post("/admin/courses/new", data={}).get_data(as_text=True)
    assert "whole number" in client.post(
        "/admin/courses/new",
        data={"code": "CSAI 301", "title": "Compilers", "credit_hours": "abc"},
    ).get_data(as_text=True)
    assert "at least 1" in client.post(
        "/admin/courses/new",
        data={"code": "CSAI 301", "title": "Compilers", "credit_hours": "0"},
    ).get_data(as_text=True)
    assert "already exists" in client.post(
        "/admin/courses/new",
        data={"code": "CSAI 201", "title": "Dup", "credit_hours": "3"},
    ).get_data(as_text=True)

    created = client.post(
        "/admin/courses/new",
        data={"code": "CSAI 301", "title": "Compilers", "description": "Parsing", "credit_hours": "3"},
        follow_redirects=True,
    )
    assert "Course created." in created.get_data(as_text=True)

    assert client.get("/admin/courses/9999/edit", follow_redirects=True).status_code == 200
    assert client.get("/admin/courses/9/edit").status_code == 200
    edited = client.post(
        "/admin/courses/9/edit",
        data={"code": "CSAI 301", "title": "Compiler Design", "description": "AST", "credit_hours": "3"},
        follow_redirects=True,
    )
    assert "Course updated." in edited.get_data(as_text=True)

    deact = client.post("/admin/courses/9/deactivate", follow_redirects=True)
    assert "Course deactivated." in deact.get_data(as_text=True)
    react = client.post("/admin/courses/9/reactivate", follow_redirects=True)
    assert "Course reactivated." in react.get_data(as_text=True)

    # Section CRUD & validation
    assert client.get("/admin/sections/new").status_code == 200
    assert "choose a course" in client.post("/admin/sections/new", data={}).get_data(as_text=True)
    assert "All fields are required." in client.post(
        "/admin/sections/new",
        data={"course_id": "1"},
    ).get_data(as_text=True)
    assert "positive whole number" in client.post(
        "/admin/sections/new",
        data={
            "course_id": "9",
            "section_code": "01",
            "semester": "Fall 2026",
            "day": "Monday",
            "start_time": "09:00",
            "end_time": "10:30",
            "capacity": "0",
            "room": "R101",
        },
    ).get_data(as_text=True)
    assert "Start time must be before end time." in client.post(
        "/admin/sections/new",
        data={
            "course_id": "9",
            "section_code": "01",
            "semester": "Fall 2026",
            "day": "Monday",
            "start_time": "11:00",
            "end_time": "10:30",
            "capacity": "20",
            "room": "R101",
        },
    ).get_data(as_text=True)

    sec_ok = client.post(
        "/admin/sections/new",
        data={
            "course_id": "9",
            "section_code": "01",
            "semester": "Spring 2027",
            "day": "Wednesday",
            "start_time": "10:00",
            "end_time": "11:30",
            "capacity": "25",
            "room": "A105",
        },
        follow_redirects=True,
    )
    assert "Section created." in sec_ok.get_data(as_text=True)

    assert client.get("/admin/sections/9999/edit", follow_redirects=True).status_code == 200
    assert client.get("/admin/sections/11/edit").status_code == 200
    sec_edit = client.post(
        "/admin/sections/11/edit",
        data={
            "course_id": "9",
            "section_code": "01",
            "semester": "Spring 2027",
            "day": "Thursday",
            "start_time": "12:00",
            "end_time": "13:30",
            "capacity": "30",
            "room": "A106",
        },
        follow_redirects=True,
    )
    assert "Section updated." in sec_edit.get_data(as_text=True)


def test_academic_record_and_guarded_section_enrollment_flows(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()

    with app.app_context():
        conn = get_connection()
        try:
            # Add a completed record for CSAI 201 so CSAI 203 prereq passes, and publish Fall 2026 sections.
            conn.execute(
                "INSERT INTO academic_records (student_id, course_id, term, credits_earned, grade_letter, grade_points) "
                "VALUES (2, 1, 'Spring 2026', 3, 'A', 4.0)"
            )
            conn.execute("UPDATE sections SET is_published = 1 WHERE semester = 'Fall 2026'")
            # Add an unpublished section and a conflicting section.
            conn.execute(
                "INSERT INTO sections (id, course_id, section_code, semester, capacity, room, is_published) "
                "VALUES (99, 5, '99', 'Fall 2026', 1, 'Z1', 0)"
            )
            conn.commit()
        finally:
            conn.close()

    login(client, "student@test.com", "Student123")
    rec_resp = client.get("/academic-record?term=Spring%202026&target_credits=120")
    assert rec_resp.status_code == 200
    assert "4.0" in rec_resp.get_data(as_text=True)

    # Trigger plan creation (id=1).
    client.get("/plan")

    # Unpublished section blocked.
    unpub = client.post("/plan/1/add-section", data={"section_id": "99"}, follow_redirects=True)
    assert "unpublished section" in unpub.get_data(as_text=True)

    # Valid section 3 (CSAI 203, prereq met) succeeds.
    ok_add = client.post("/plan/1/add-section", data={"section_id": "3"}, follow_redirects=True)
    assert "Section added to your plan." in ok_add.get_data(as_text=True)

    # Duplicate course section blocked (CSAI 203 already in plan; try adding CSAI 201 section 1 then duplicate 2).
    client.post("/plan/1/add-section", data={"section_id": "1"})
    dup_course = client.post("/plan/1/add-section", data={"section_id": "2"}, follow_redirects=True)
    assert "more than one section" in dup_course.get_data(as_text=True)

    # Schedule conflict blocked (MATH 205 section 7: Mon 08:00-09:30 overlaps CSAI 201 section 1: Mon 09:00-10:30).
    conflict = client.post("/plan/1/add-section", data={"section_id": "7"}, follow_redirects=True)
    assert "schedule conflict" in conflict.get_data(as_text=True)

    # Unmet prerequisite blocked (CSAI 240 section 9 requires CSAI 203 completed).
    prereq = client.post("/plan/1/add-section", data={"section_id": "9"}, follow_redirects=True)
    assert "Prerequisites not met" in prereq.get_data(as_text=True)

    # Timetable page renders conflict-free with planned credits.
    tt_resp = client.get("/plan/1/timetable")
    assert tt_resp.status_code == 200
    assert "CSAI 203" in tt_resp.get_data(as_text=True)

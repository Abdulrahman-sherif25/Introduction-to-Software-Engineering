"""Smoke and route-guard tests for the Flask application."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app import app


def make_client():
    app.config.update(TESTING=True, SECRET_KEY="test-secret")
    return app.test_client()


def test_home_redirects_to_login_for_anonymous_user():
    response = make_client().get("/", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_page_loads():
    response = make_client().get("/login")
    assert response.status_code == 200


def test_phase5_routes_are_registered():
    endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
    assert "phase5.academic_record" in endpoints
    assert "phase5.plan_timetable" in endpoints
    assert "phase5.add_prerequisite" in endpoints
    assert "phase5.publish_semester" in endpoints


def test_academic_record_requires_login():
    response = make_client().get("/academic-record", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_nonexistent_plan_timetable_redirects_to_plan_view():
    client = make_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 2
        sess["role"] = "student"
        sess["full_name"] = "Test Student"
    response = client.get("/plan/99999/timetable", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/plan")


def test_add_section_guarded_rejects_missing_section_id():
    client = make_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 2
        sess["role"] = "student"
        sess["full_name"] = "Test Student"
    response = client.post("/plan/1/add-section", data={}, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/plan")


def test_admin_prerequisite_route_denies_student():
    client = make_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 2
        sess["role"] = "student"
        sess["full_name"] = "Test Student"
    response = client.post(
        "/admin/prerequisites",
        data={"course_id": "2", "prerequisite_course_id": "1"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "/catalog" in response.headers["Location"]


def test_admin_courses_renders_prerequisite_form():
    client = make_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["role"] = "admin"
        sess["full_name"] = "System Admin"
    response = client.get("/admin/courses")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'action="/admin/prerequisites"' in html
    assert 'name="prerequisite_course_id"' in html
    assert 'name="min_grade"' in html


def test_admin_sections_renders_publish_semester_form():
    client = make_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["role"] = "admin"
        sess["full_name"] = "System Admin"
    response = client.get("/admin/sections")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "/admin/semesters/Fall%202026/publish" in html or "/admin/semesters/Fall 2026/publish" in html
    assert "Publish Fall 2026" in html


def test_admin_prerequisite_and_publish_flow(tmp_path, monkeypatch):
    import database as db_module

    test_db = tmp_path / "admin_flow.db"
    monkeypatch.setattr(db_module, "DATABASE_PATH", str(test_db))
    db_module.init_db()

    client = make_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["role"] = "admin"
        sess["full_name"] = "System Admin"

    # Reject self-dependency cycle.
    cycle_resp = client.post(
        "/admin/prerequisites",
        data={"course_id": "1", "prerequisite_course_id": "1", "min_grade": "C"},
        follow_redirects=True,
    )
    assert cycle_resp.status_code == 200
    assert "circular dependency" in cycle_resp.get_data(as_text=True)

    # Add a valid prerequisite between MATH 205 (5) and CSAI 220 (4).
    ok_resp = client.post(
        "/admin/prerequisites",
        data={"course_id": "4", "prerequisite_course_id": "5", "min_grade": "C"},
        follow_redirects=True,
    )
    assert ok_resp.status_code == 200
    assert "Prerequisite added." in ok_resp.get_data(as_text=True)

    # Publish Fall 2026 semester.
    pub_resp = client.post("/admin/semesters/Fall%202026/publish", follow_redirects=True)
    assert pub_resp.status_code == 200
    assert "Semester sections published." in pub_resp.get_data(as_text=True)
    assert "Published" in pub_resp.get_data(as_text=True)

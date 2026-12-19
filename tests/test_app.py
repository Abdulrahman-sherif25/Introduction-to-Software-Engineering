"""Smoke, app-factory, and route-guard tests for the Flask application."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app import create_app


def make_app(tmp_path):
    return create_app("testing", test_config={"DATABASE_PATH": str(tmp_path / "test.db")})


def make_client(tmp_path):
    return make_app(tmp_path).test_client()


def test_create_app_registers_domain_blueprints(tmp_path):
    flask_app = make_app(tmp_path)
    assert set(flask_app.blueprints.keys()) == {"auth", "catalog", "plan", "profile", "admin", "academic"}


def test_create_app_supports_environment_configs(tmp_path):
    dev_app = create_app("development", test_config={"DATABASE_PATH": str(tmp_path / "dev.db")})
    test_app = create_app("testing")
    prod_app = create_app("production", test_config={"DATABASE_PATH": str(tmp_path / "prod.db")})
    try:
        assert dev_app.config["DEBUG"] is True
        assert test_app.config["TESTING"] is True
        assert prod_app.config["DEBUG"] is False
        assert test_app.config["DATABASE_PATH"] != prod_app.config["DATABASE_PATH"]
        assert os.path.exists(test_app.config["DATABASE_PATH"])
    finally:
        if os.path.exists(test_app.config["DATABASE_PATH"]):
            os.remove(test_app.config["DATABASE_PATH"])


def test_home_redirects_to_login_for_anonymous_user(tmp_path):
    response = make_client(tmp_path).get("/", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_page_loads(tmp_path):
    response = make_client(tmp_path).get("/login")
    assert response.status_code == 200


def test_academic_routes_are_registered(tmp_path):
    endpoints = {rule.endpoint for rule in make_app(tmp_path).url_map.iter_rules()}
    assert "academic.academic_record" in endpoints
    assert "academic.plan_timetable" in endpoints
    assert "academic.add_prerequisite" in endpoints
    assert "academic.publish_semester" in endpoints


def test_academic_record_requires_login(tmp_path):
    response = make_client(tmp_path).get("/academic-record", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_nonexistent_plan_timetable_redirects_to_plan_view(tmp_path):
    client = make_client(tmp_path)
    with client.session_transaction() as sess:
        sess["user_id"] = 2
        sess["role"] = "student"
        sess["full_name"] = "Test Student"
    response = client.get("/plan/99999/timetable", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/plan")


def test_add_section_guarded_rejects_missing_section_id(tmp_path):
    client = make_client(tmp_path)
    with client.session_transaction() as sess:
        sess["user_id"] = 2
        sess["role"] = "student"
        sess["full_name"] = "Test Student"
    response = client.post("/plan/1/add-section", data={}, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/plan")


def test_admin_prerequisite_route_denies_student(tmp_path):
    client = make_client(tmp_path)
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


def test_admin_courses_renders_prerequisite_form(tmp_path):
    client = make_client(tmp_path)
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


def test_admin_sections_renders_publish_semester_form(tmp_path):
    client = make_client(tmp_path)
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["role"] = "admin"
        sess["full_name"] = "System Admin"
    response = client.get("/admin/sections")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "/admin/semesters/Fall%202026/publish" in html or "/admin/semesters/Fall 2026/publish" in html
    assert "Publish Fall 2026" in html


def test_admin_prerequisite_and_publish_flow(tmp_path):
    client = make_client(tmp_path)
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["role"] = "admin"
        sess["full_name"] = "System Admin"

    cycle_resp = client.post(
        "/admin/prerequisites",
        data={"course_id": "1", "prerequisite_course_id": "1", "min_grade": "C"},
        follow_redirects=True,
    )
    assert cycle_resp.status_code == 200
    assert "circular dependency" in cycle_resp.get_data(as_text=True)

    ok_resp = client.post(
        "/admin/prerequisites",
        data={"course_id": "4", "prerequisite_course_id": "5", "min_grade": "C"},
        follow_redirects=True,
    )
    assert ok_resp.status_code == 200
    assert "Prerequisite added." in ok_resp.get_data(as_text=True)

    pub_resp = client.post("/admin/semesters/Fall%202026/publish", follow_redirects=True)
    assert pub_resp.status_code == 200
    assert "Semester sections published." in pub_resp.get_data(as_text=True)
    assert "Published" in pub_resp.get_data(as_text=True)

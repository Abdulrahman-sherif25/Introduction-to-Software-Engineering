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

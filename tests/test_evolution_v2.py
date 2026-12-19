"""Tests for requirements evolution v2 features (FR21-FR25)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app import create_app
from services.planner_service import check_credit_hour_cap


def make_client(tmp_path, max_credits=18):
    app = create_app(
        "testing",
        test_config={
            "DATABASE_PATH": str(tmp_path / "evo.db"),
            "MAX_SEMESTER_CREDITS": max_credits,
        },
    )
    return app, app.test_client()


def login_as(client, user_id, role, full_name):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["role"] = role
        sess["full_name"] = full_name


def test_fr21_wishlist_add_duplicate_and_remove(tmp_path):
    _, client = make_client(tmp_path)
    login_as(client, 2, "student", "Test Student")

    add_resp = client.post("/wishlist/add/1", follow_redirects=True)
    assert "Course added to your wishlist." in add_resp.get_data(as_text=True)

    dup_resp = client.post("/wishlist/add/1", follow_redirects=True)
    assert "already in your wishlist" in dup_resp.get_data(as_text=True)

    page = client.get("/wishlist")
    assert page.status_code == 200
    assert "CSAI 201" in page.get_data(as_text=True)

    rem_resp = client.post("/wishlist/remove/1", follow_redirects=True)
    assert "Course removed from your wishlist." in rem_resp.get_data(as_text=True)
    assert "No bookmarked courses yet." in rem_resp.get_data(as_text=True)


def test_fr22_credit_hour_cap_boundary_and_plan_warning(tmp_path):
    assert check_credit_hour_cap(18, 18) == (False, "")
    exceeds, msg = check_credit_hour_cap(19, 18)
    assert exceeds is True and "19" in msg and "18" in msg

    _, client = make_client(tmp_path, max_credits=5)
    login_as(client, 2, "student", "Test Student")
    client.post("/plan/add/1")  # 3 credits
    client.post("/plan/add/3")  # 3 credits -> total 6 > cap 5
    plan_resp = client.get("/plan")
    assert plan_resp.status_code == 200
    assert "exceeds the 5-credit semester cap" in plan_resp.get_data(as_text=True)


def test_fr23_export_timetable_csv_json_and_errors(tmp_path):
    _, client = make_client(tmp_path)
    login_as(client, 2, "student", "Test Student")
    client.post("/plan/add/1")

    csv_resp = client.get("/plan/1/timetable/export/csv")
    assert csv_resp.status_code == 200
    assert csv_resp.mimetype == "text/csv"
    body = csv_resp.get_data(as_text=True)
    assert "day,start_time,end_time,course_code" in body
    assert "CSAI 201" in body

    json_resp = client.get("/plan/1/timetable/export/json")
    assert json_resp.status_code == 200
    payload = json_resp.get_json()
    assert payload["meetings"][0]["course_code"] == "CSAI 201"

    bad_fmt = client.get("/plan/1/timetable/export/xml")
    assert bad_fmt.status_code == 400

    missing_plan = client.get("/plan/999/timetable/export/json")
    assert missing_plan.status_code == 404


def test_fr24_catalog_filters_by_department_and_credits(tmp_path):
    _, client = make_client(tmp_path)
    login_as(client, 2, "student", "Test Student")

    math_resp = client.get("/catalog?dept=MATH")
    html = math_resp.get_data(as_text=True)
    assert "MATH 205" in html
    assert "CSAI 201" not in html

    four_credit = client.get("/catalog?dept=CSAI&credits=4")
    html4 = four_credit.get_data(as_text=True)
    assert "CSAI 250" in html4
    assert "CSAI 201" not in html4


def test_fr25_admin_dashboard_utilization_and_access_control(tmp_path):
    _, client = make_client(tmp_path)
    login_as(client, 2, "student", "Test Student")
    denied = client.get("/admin/dashboard", follow_redirects=False)
    assert denied.status_code == 302
    assert "/catalog" in denied.headers["Location"]

    client.post("/plan/add/1")  # Enroll 1 student in section 1 (capacity 30)
    login_as(client, 1, "admin", "System Admin")
    resp = client.get("/admin/dashboard")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Capacity &amp; Utilization Summary" in html
    assert "3.3%" in html  # 1 / 30 rounded to 1 decimal place

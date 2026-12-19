from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from controllers.auth_controller import login_required
from repositories import CourseRepository, SectionRepository
from services.planner_service import GRADE_SCALE, parse_time_to_minutes

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
course_repo = CourseRepository()
section_repo = SectionRepository()

DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def is_admin():
    return session.get("role") == "admin"


def deny_access():
    flash("You are not allowed to open this page.", "error")
    return redirect(url_for("catalog.catalog_list"))


def empty_course_values():
    return {"code": "", "title": "", "description": "", "credit_hours": ""}


def course_values(course):
    return {
        "code": course["code"],
        "title": course["title"],
        "description": course["description"] or "",
        "credit_hours": str(course["credit_hours"]),
    }


def read_course_form(form):
    return {
        "code": form.get("code", "").strip().upper(),
        "title": form.get("title", "").strip(),
        "description": form.get("description", "").strip(),
        "credit_hours": form.get("credit_hours", "").strip(),
    }


def check_course_form(values, course_id):
    if values["code"] == "" or values["title"] == "" or values["credit_hours"] == "":
        return "Code, title and credit hours are required."
    try:
        credit_hours = int(values["credit_hours"])
    except ValueError:
        return "Credit hours must be a whole number."
    if credit_hours < 1:
        return "Credit hours must be at least 1."
    existing = course_repo.find_by_code(values["code"])
    if existing is not None and existing["id"] != course_id:
        return "This course code already exists."
    return ""


def empty_section_values():
    return {
        "course_id": "",
        "section_code": "",
        "semester": "Fall 2026",
        "day": "Monday",
        "start_time": "",
        "end_time": "",
        "capacity": "",
        "room": "",
    }


def section_values(section):
    return {
        "course_id": str(section["course_id"]),
        "section_code": section["section_code"],
        "semester": section["semester"],
        "day": section["day"] or "Monday",
        "start_time": section["start_time"] or "",
        "end_time": section["end_time"] or "",
        "capacity": str(section["capacity"]),
        "room": section["room"] or "",
    }


def read_section_form(form):
    return {
        "course_id": form.get("course_id", "").strip(),
        "section_code": form.get("section_code", "").strip(),
        "semester": form.get("semester", "").strip(),
        "day": form.get("day", "").strip(),
        "start_time": form.get("start_time", "").strip(),
        "end_time": form.get("end_time", "").strip(),
        "capacity": form.get("capacity", "").strip(),
        "room": form.get("room", "").strip(),
    }


def check_section_form(values):
    if values["course_id"] == "":
        return "Please choose a course."
    if values["section_code"] == "" or values["semester"] == "" or values["day"] == "":
        return "All fields are required."
    if values["start_time"] == "" or values["end_time"] == "" or values["capacity"] == "" or values["room"] == "":
        return "All fields are required."
    try:
        course_id = int(values["course_id"])
    except ValueError:
        return "Please choose a valid course."
    if course_repo.get_by_id(course_id) is None:
        return "Please choose a valid course."
    if values["day"] not in DAYS:
        return "Please choose a valid day."
    try:
        capacity = int(values["capacity"])
    except ValueError:
        return "Capacity must be a whole number."
    if capacity < 1:
        return "Capacity must be a positive whole number."
    try:
        start_minutes = parse_time_to_minutes(values["start_time"])
        end_minutes = parse_time_to_minutes(values["end_time"])
    except ValueError:
        return "Start and end times must use HH:MM format."
    if start_minutes >= end_minutes:
        return "Start time must be before end time."
    return ""


@admin_bp.route("/dashboard")
@login_required
def dashboard():
    if not is_admin():
        return deny_access()
    summary = section_repo.get_utilization_summary()
    return render_template("admin_dashboard.html", summary=summary)


@admin_bp.route("/courses")
@login_required
def admin_courses():
    if not is_admin():
        return deny_access()
    courses = course_repo.list_for_admin()
    return render_template("admin_courses.html", courses=courses, grade_options=list(GRADE_SCALE.keys()))


@admin_bp.route("/courses/new", methods=["GET", "POST"])
@login_required
def new_course():
    if not is_admin():
        return deny_access()
    if request.method == "POST":
        values = read_course_form(request.form)
        error = check_course_form(values, 0)
        if error != "":
            flash(error, "error")
            return render_template("admin_course_form.html", values=values, course_id=0)
        course_repo.create(
            values["code"],
            values["title"],
            values["description"],
            int(values["credit_hours"]),
        )
        flash("Course created.", "success")
        return redirect(url_for("admin.admin_courses"))
    return render_template("admin_course_form.html", values=empty_course_values(), course_id=0)


@admin_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@login_required
def edit_course(course_id):
    if not is_admin():
        return deny_access()
    course = course_repo.get_by_id(course_id)
    if course is None:
        flash("Course not found.", "error")
        return redirect(url_for("admin.admin_courses"))
    if request.method == "POST":
        values = read_course_form(request.form)
        error = check_course_form(values, course_id)
        if error != "":
            flash(error, "error")
            return render_template("admin_course_form.html", values=values, course_id=course_id)
        course_repo.update(
            course_id,
            values["code"],
            values["title"],
            values["description"],
            int(values["credit_hours"]),
        )
        flash("Course updated.", "success")
        return redirect(url_for("admin.admin_courses"))
    return render_template("admin_course_form.html", values=course_values(course), course_id=course_id)


@admin_bp.route("/courses/<int:course_id>/deactivate", methods=["POST"])
@login_required
def deactivate_course(course_id):
    if not is_admin():
        return deny_access()
    if course_repo.get_by_id(course_id) is None:
        flash("Course not found.", "error")
    else:
        course_repo.set_active(course_id, 0)
        flash("Course deactivated.", "success")
    return redirect(url_for("admin.admin_courses"))


@admin_bp.route("/courses/<int:course_id>/reactivate", methods=["POST"])
@login_required
def reactivate_course(course_id):
    if not is_admin():
        return deny_access()
    if course_repo.get_by_id(course_id) is None:
        flash("Course not found.", "error")
    else:
        course_repo.set_active(course_id, 1)
        flash("Course reactivated.", "success")
    return redirect(url_for("admin.admin_courses"))


@admin_bp.route("/sections")
@login_required
def admin_sections():
    if not is_admin():
        return deny_access()
    sections = section_repo.list_all()
    semesters = sorted({section["semester"] for section in sections})
    return render_template("admin_sections.html", sections=sections, semesters=semesters)


@admin_bp.route("/sections/new", methods=["GET", "POST"])
@login_required
def new_section():
    if not is_admin():
        return deny_access()
    courses = course_repo.list_for_admin()
    if request.method == "POST":
        values = read_section_form(request.form)
        error = check_section_form(values)
        if error != "":
            flash(error, "error")
            return render_template(
                "admin_section_form.html",
                values=values,
                courses=courses,
                days=DAYS,
                section_id=0,
            )
        section_repo.create(
            int(values["course_id"]),
            values["section_code"],
            values["semester"],
            values["day"],
            values["start_time"],
            values["end_time"],
            int(values["capacity"]),
            values["room"],
        )
        flash("Section created.", "success")
        return redirect(url_for("admin.admin_sections"))
    return render_template(
        "admin_section_form.html",
        values=empty_section_values(),
        courses=courses,
        days=DAYS,
        section_id=0,
    )


@admin_bp.route("/sections/<int:section_id>/edit", methods=["GET", "POST"])
@login_required
def edit_section(section_id):
    if not is_admin():
        return deny_access()
    section = section_repo.get_details(section_id)
    if section is None:
        flash("Section not found.", "error")
        return redirect(url_for("admin.admin_sections"))
    courses = course_repo.list_for_admin()
    if request.method == "POST":
        values = read_section_form(request.form)
        error = check_section_form(values)
        if error != "":
            flash(error, "error")
            return render_template(
                "admin_section_form.html",
                values=values,
                courses=courses,
                days=DAYS,
                section_id=section_id,
            )
        section_repo.update(
            section_id,
            int(values["course_id"]),
            values["section_code"],
            values["semester"],
            values["day"],
            values["start_time"],
            values["end_time"],
            int(values["capacity"]),
            values["room"],
        )
        flash("Section updated.", "success")
        return redirect(url_for("admin.admin_sections"))
    return render_template(
        "admin_section_form.html",
        values=section_values(section),
        courses=courses,
        days=DAYS,
        section_id=section_id,
    )

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from controllers.auth_controller import login_required
from models.course_model import (
    create_course,
    find_course_by_code,
    get_all_courses_for_admin,
    get_course_by_id,
    set_course_active,
    update_course,
)
from models.section_model import (
    create_section,
    get_all_sections,
    get_section_by_id,
    get_section_details,
    update_section,
)
from services.planner_service import GRADE_SCALE, parse_time_to_minutes

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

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
    values = {}
    values["code"] = ""
    values["title"] = ""
    values["description"] = ""
    values["credit_hours"] = ""
    return values


def course_values(course):
    values = {}
    values["code"] = course["code"]
    values["title"] = course["title"]
    values["description"] = course["description"] or ""
    values["credit_hours"] = str(course["credit_hours"])
    return values


def read_course_form(form):
    values = {}
    values["code"] = form.get("code", "").strip().upper()
    values["title"] = form.get("title", "").strip()
    values["description"] = form.get("description", "").strip()
    values["credit_hours"] = form.get("credit_hours", "").strip()
    return values


def check_course_form(values, course_id):
    if values["code"] == "" or values["title"] == "" or values["credit_hours"] == "":
        return "Code, title and credit hours are required."
    try:
        credit_hours = int(values["credit_hours"])
    except ValueError:
        return "Credit hours must be a whole number."
    if credit_hours < 1:
        return "Credit hours must be at least 1."
    existing = find_course_by_code(values["code"])
    if existing is not None and existing["id"] != course_id:
        return "This course code already exists."
    return ""


def empty_section_values():
    values = {}
    values["course_id"] = ""
    values["section_code"] = ""
    values["semester"] = "Fall 2026"
    values["day"] = "Monday"
    values["start_time"] = ""
    values["end_time"] = ""
    values["capacity"] = ""
    values["room"] = ""
    return values


def section_values(section):
    values = {}
    values["course_id"] = str(section["course_id"])
    values["section_code"] = section["section_code"]
    values["semester"] = section["semester"]
    values["day"] = section["day"] or "Monday"
    values["start_time"] = section["start_time"] or ""
    values["end_time"] = section["end_time"] or ""
    values["capacity"] = str(section["capacity"])
    values["room"] = section["room"] or ""
    return values


def read_section_form(form):
    values = {}
    values["course_id"] = form.get("course_id", "").strip()
    values["section_code"] = form.get("section_code", "").strip()
    values["semester"] = form.get("semester", "").strip()
    values["day"] = form.get("day", "").strip()
    values["start_time"] = form.get("start_time", "").strip()
    values["end_time"] = form.get("end_time", "").strip()
    values["capacity"] = form.get("capacity", "").strip()
    values["room"] = form.get("room", "").strip()
    return values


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
    if get_course_by_id(course_id) is None:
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


@admin_bp.route("/courses")
@login_required
def admin_courses():
    if not is_admin():
        return deny_access()
    courses = get_all_courses_for_admin()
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
        create_course(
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
    course = get_course_by_id(course_id)
    if course is None:
        flash("Course not found.", "error")
        return redirect(url_for("admin.admin_courses"))
    if request.method == "POST":
        values = read_course_form(request.form)
        error = check_course_form(values, course_id)
        if error != "":
            flash(error, "error")
            return render_template("admin_course_form.html", values=values, course_id=course_id)
        update_course(
            course_id,
            values["code"],
            values["title"],
            values["description"],
            int(values["credit_hours"]),
        )
        flash("Course updated.", "success")
        return redirect(url_for("admin.admin_courses"))
    return render_template(
        "admin_course_form.html",
        values=course_values(course),
        course_id=course_id,
    )


@admin_bp.route("/courses/<int:course_id>/deactivate", methods=["POST"])
@login_required
def deactivate_course(course_id):
    if not is_admin():
        return deny_access()
    if get_course_by_id(course_id) is None:
        flash("Course not found.", "error")
    else:
        set_course_active(course_id, 0)
        flash("Course deactivated.", "success")
    return redirect(url_for("admin.admin_courses"))


@admin_bp.route("/courses/<int:course_id>/reactivate", methods=["POST"])
@login_required
def reactivate_course(course_id):
    if not is_admin():
        return deny_access()
    if get_course_by_id(course_id) is None:
        flash("Course not found.", "error")
    else:
        set_course_active(course_id, 1)
        flash("Course reactivated.", "success")
    return redirect(url_for("admin.admin_courses"))


@admin_bp.route("/sections")
@login_required
def admin_sections():
    if not is_admin():
        return deny_access()
    sections = get_all_sections()
    semesters = sorted({section["semester"] for section in sections})
    return render_template("admin_sections.html", sections=sections, semesters=semesters)


@admin_bp.route("/sections/new", methods=["GET", "POST"])
@login_required
def new_section():
    if not is_admin():
        return deny_access()
    courses = get_all_courses_for_admin()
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
        create_section(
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
    section = get_section_details(section_id)
    if section is None:
        flash("Section not found.", "error")
        return redirect(url_for("admin.admin_sections"))
    courses = get_all_courses_for_admin()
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
        update_section(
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

import csv
import io
import sqlite3
from functools import wraps

from flask import Blueprint, Response, current_app, flash, jsonify, redirect, render_template, request, session, url_for

from controllers.admin_controller import deny_access, is_admin
from controllers.auth_controller import login_required
from repositories import CourseRepository, PlanRepository, SectionRepository, UserRepository
from services.planner_service import (
    GRADE_SCALE,
    build_weekly_timetable,
    calculate_gpa,
    check_credit_hour_cap,
    check_section_capacity,
    detect_timetable_conflicts,
    has_prerequisite_cycle,
    validate_prerequisites,
    validate_semester_publication,
)

academic_bp = Blueprint("academic", __name__)
user_repo = UserRepository()
course_repo = CourseRepository()
section_repo = SectionRepository()
plan_repo = PlanRepository()


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_admin():
            return deny_access()
        return fn(*args, **kwargs)

    return wrapper


@academic_bp.route("/academic-record")
@login_required
def academic_record():
    student_id = session["user_id"]
    term_filter = (request.args.get("term") or "").strip()
    try:
        target_credits = int(request.args.get("target_credits") or 120)
    except (TypeError, ValueError):
        target_credits = 120
    if target_credits <= 0:
        target_credits = 120

    rows = user_repo.get_academic_records(student_id, term_filter)
    gpa, eligible_credits = calculate_gpa(rows)
    progress_pct = round(min(100.0, (eligible_credits / target_credits) * 100), 1)

    return render_template(
        "academic_record.html",
        records=rows,
        gpa=gpa,
        eligible_credits=eligible_credits,
        target_credits=target_credits,
        progress_pct=progress_pct,
        term_filter=term_filter,
    )


@academic_bp.route("/plan/<int:plan_id>/timetable")
@login_required
def plan_timetable(plan_id: int):
    plan = plan_repo.get_for_student_by_id(plan_id, session["user_id"])
    if not plan:
        flash("Plan not found or not owned by your account.", "error")
        return redirect(url_for("plan.view_plan"))

    meetings = plan_repo.get_plan_meetings(plan_id)
    conflicts = detect_timetable_conflicts(meetings)
    timetable = build_weekly_timetable(meetings)
    planned_credits = sum({m["section_id"]: m["credit_hours"] for m in meetings}.values())
    max_credits = current_app.config.get("MAX_SEMESTER_CREDITS", 18)
    exceeds_cap, cap_warning = check_credit_hour_cap(planned_credits, max_credits)

    return render_template(
        "timetable.html",
        plan=dict(plan),
        timetable=timetable,
        conflicts=conflicts,
        planned_credits=planned_credits,
        max_credits=max_credits,
        exceeds_cap=exceeds_cap,
        cap_warning=cap_warning,
    )


@academic_bp.route("/plan/<int:plan_id>/timetable/export/<string:export_format>")
@login_required
def export_timetable(plan_id: int, export_format: str):
    fmt = export_format.strip().lower()
    if fmt not in {"csv", "json"}:
        return jsonify({"error": "Unsupported export format. Use csv or json."}), 400

    plan = plan_repo.get_for_student_by_id(plan_id, session["user_id"])
    if not plan:
        return jsonify({"error": "Plan not found."}), 404

    meetings = plan_repo.get_plan_meetings(plan_id)
    if fmt == "json":
        return jsonify({"plan": dict(plan), "meetings": meetings})

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["day", "start_time", "end_time", "course_code", "course_title", "section_code", "room", "credit_hours"])
    for item in meetings:
        writer.writerow([
            item["day"],
            item["start_time"],
            item["end_time"],
            item["course_code"],
            item["course_title"],
            item["section_code"],
            item.get("room") or "",
            item["credit_hours"],
        ])
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=timetable_{plan_id}.csv"},
    )


@academic_bp.route("/plan/<int:plan_id>/add-section", methods=["POST"])
@login_required
def add_section_guarded(plan_id: int):
    section_id = request.form.get("section_id", type=int)
    if section_id is None:
        flash("Invalid section identifier.", "error")
        return redirect(url_for("plan.view_plan"))

    plan = plan_repo.get_for_student_by_id(plan_id, session["user_id"])
    section = section_repo.get_by_id(section_id)
    if not plan or not section:
        flash("Invalid plan or section.", "error")
        return redirect(url_for("catalog.catalog_list"))

    if section["semester"] != plan["semester"]:
        flash("Cannot add a section from a different semester to this plan.", "error")
        return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

    if not section["is_published"]:
        flash("Cannot add an unpublished section.", "error")
        return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

    if plan_repo.course_is_in_plan(plan_id, section["course_id"]):
        flash("Cannot add more than one section of the same course to a plan.", "error")
        return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

    missing_prereqs = validate_prerequisites(course_repo, user_repo, session["user_id"], section["course_id"])
    if missing_prereqs:
        flash("Prerequisites not met: " + " | ".join(missing_prereqs), "error")
        return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

    is_available, enrolled, cap = check_section_capacity(section_repo, section_id)
    if not is_available:
        flash(f"Section is full ({enrolled}/{cap}).", "error")
        return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

    existing_meetings = plan_repo.get_plan_meetings(plan_id)
    new_meetings = section_repo.get_meetings(section_id)
    if detect_timetable_conflicts(existing_meetings + new_meetings):
        flash("Cannot add section due to a schedule conflict.", "error")
        return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

    plan_repo.add_section(plan_id, section_id)
    flash("Section added to your plan.", "success")
    return redirect(url_for("academic.plan_timetable", plan_id=plan_id))


@academic_bp.route("/admin/prerequisites", methods=["POST"])
@login_required
@admin_required
def add_prerequisite():
    course_id = request.form.get("course_id", type=int)
    prerequisite_id = request.form.get("prerequisite_course_id", type=int)
    min_grade = (request.form.get("min_grade") or "").strip().upper() or None
    if not course_id or not prerequisite_id or (min_grade and min_grade not in GRADE_SCALE):
        flash("Invalid prerequisite details.", "error")
        return redirect(url_for("admin.admin_courses"))

    if has_prerequisite_cycle(course_repo, course_id, prerequisite_id):
        flash("Adding this prerequisite would create a circular dependency.", "error")
        return redirect(url_for("admin.admin_courses"))
    try:
        course_repo.add_prerequisite(course_id, prerequisite_id, min_grade)
        flash("Prerequisite added.", "success")
    except sqlite3.IntegrityError:
        flash("Could not add prerequisite; check that courses exist and the rule is not duplicated.", "error")
    return redirect(url_for("admin.admin_courses"))


@academic_bp.route("/admin/semesters/<path:semester>/publish", methods=["POST"])
@login_required
@admin_required
def publish_semester(semester: str):
    issues = validate_semester_publication(section_repo, semester)
    if issues:
        flash("Cannot publish semester: " + " | ".join(issues), "error")
        return redirect(url_for("admin.admin_sections"))
    section_repo.publish_semester(semester)
    flash("Semester sections published.", "success")
    return redirect(url_for("admin.admin_sections"))

import sqlite3
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from controllers.admin_controller import deny_access, is_admin
from controllers.auth_controller import login_required
from database import get_connection
from services.planner_service import (
    GRADE_SCALE,
    build_weekly_timetable,
    calculate_gpa,
    check_section_capacity,
    detect_timetable_conflicts,
    has_prerequisite_cycle,
    validate_prerequisites,
    validate_semester_publication,
)

academic_bp = Blueprint("academic", __name__)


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

    conn = get_connection()
    try:
        query = """
            SELECT ar.term, ar.credits_earned, ar.grade_letter, ar.grade_points, c.code, c.title
            FROM academic_records ar
            JOIN courses c ON c.id = ar.course_id
            WHERE ar.student_id = ?
        """
        params = [student_id]
        if term_filter:
            query += " AND ar.term = ?"
            params.append(term_filter)
        query += " ORDER BY ar.term DESC, c.code ASC"
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    finally:
        conn.close()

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
    conn = get_connection()
    try:
        plan = conn.execute(
            "SELECT * FROM semester_plans WHERE id = ? AND student_id = ?",
            (plan_id, session["user_id"]),
        ).fetchone()
        if not plan:
            flash("Plan not found or not owned by your account.", "error")
            return redirect(url_for("plan.view_plan"))

        meetings = [
            dict(r)
            for r in conn.execute(
                """
                SELECT m.day, m.start_time, m.end_time, s.id AS section_id,
                       s.section_code, s.room, c.code AS course_code, c.title AS course_title,
                       c.credit_hours
                FROM plan_sections ps
                JOIN sections s ON s.id = ps.section_id
                JOIN courses c ON c.id = s.course_id
                JOIN meetings m ON m.section_id = s.id
                WHERE ps.plan_id = ?
                """,
                (plan_id,),
            ).fetchall()
        ]
    finally:
        conn.close()

    conflicts = detect_timetable_conflicts(meetings)
    timetable = build_weekly_timetable(meetings)
    planned_credits = sum({m["section_id"]: m["credit_hours"] for m in meetings}.values())

    return render_template(
        "timetable.html",
        plan=dict(plan),
        timetable=timetable,
        conflicts=conflicts,
        planned_credits=planned_credits,
    )


@academic_bp.route("/plan/<int:plan_id>/add-section", methods=["POST"])
@login_required
def add_section_guarded(plan_id: int):
    section_id = request.form.get("section_id", type=int)
    if section_id is None:
        flash("Invalid section identifier.", "error")
        return redirect(url_for("plan.view_plan"))

    conn = get_connection()
    try:
        plan = conn.execute(
            "SELECT * FROM semester_plans WHERE id = ? AND student_id = ?",
            (plan_id, session["user_id"]),
        ).fetchone()
        section = conn.execute("SELECT * FROM sections WHERE id = ?", (section_id,)).fetchone()

        if not plan or not section:
            flash("Invalid plan or section.", "error")
            return redirect(url_for("catalog.catalog_list"))

        if section["semester"] != plan["semester"]:
            flash("Cannot add a section from a different semester to this plan.", "error")
            return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

        if not section["is_published"]:
            flash("Cannot add an unpublished section.", "error")
            return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

        duplicate_course = conn.execute(
            """SELECT 1 FROM plan_sections ps
               JOIN sections existing ON existing.id = ps.section_id
               WHERE ps.plan_id = ? AND existing.course_id = ?""",
            (plan_id, section["course_id"]),
        ).fetchone()
        if duplicate_course:
            flash("Cannot add more than one section of the same course to a plan.", "error")
            return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

        missing_prereqs = validate_prerequisites(conn, session["user_id"], section["course_id"])
        if missing_prereqs:
            flash("Prerequisites not met: " + " | ".join(missing_prereqs), "error")
            return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

        is_available, enrolled, cap = check_section_capacity(conn, section_id)
        if not is_available:
            flash(f"Section is full ({enrolled}/{cap}).", "error")
            return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

        existing_meetings = [
            dict(row)
            for row in conn.execute(
                """SELECT m.day, m.start_time, m.end_time, s.id AS section_id,
                          s.section_code, c.code AS course_code
                   FROM plan_sections ps
                   JOIN sections s ON s.id = ps.section_id
                   JOIN courses c ON c.id = s.course_id
                   JOIN meetings m ON m.section_id = s.id
                   WHERE ps.plan_id = ?""",
                (plan_id,),
            ).fetchall()
        ]
        new_meetings = [
            dict(row)
            for row in conn.execute(
                "SELECT day, start_time, end_time, ? AS section_id, section_code, "
                "(SELECT code FROM courses WHERE id = sections.course_id) AS course_code "
                "FROM meetings JOIN sections ON sections.id = meetings.section_id "
                "WHERE sections.id = ?",
                (section_id, section_id),
            ).fetchall()
        ]
        if detect_timetable_conflicts(existing_meetings + new_meetings):
            flash("Cannot add section due to a schedule conflict.", "error")
            return redirect(url_for("academic.plan_timetable", plan_id=plan_id))

        conn.execute(
            "INSERT INTO plan_sections (plan_id, section_id) VALUES (?, ?)",
            (plan_id, section_id),
        )
        conn.commit()
    finally:
        conn.close()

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

    conn = get_connection()
    try:
        if has_prerequisite_cycle(conn, course_id, prerequisite_id):
            flash("Adding this prerequisite would create a circular dependency.", "error")
            return redirect(url_for("admin.admin_courses"))
        conn.execute(
            "INSERT INTO prerequisites (course_id, prerequisite_course_id, min_grade) VALUES (?, ?, ?)",
            (course_id, prerequisite_id, min_grade),
        )
        conn.commit()
        flash("Prerequisite added.", "success")
    except sqlite3.IntegrityError:
        conn.rollback()
        flash("Could not add prerequisite; check that courses exist and the rule is not duplicated.", "error")
    finally:
        conn.close()
    return redirect(url_for("admin.admin_courses"))


@academic_bp.route("/admin/semesters/<path:semester>/publish", methods=["POST"])
@login_required
@admin_required
def publish_semester(semester: str):
    conn = get_connection()
    try:
        issues = validate_semester_publication(conn, semester)
        if issues:
            flash("Cannot publish semester: " + " | ".join(issues), "error")
            return redirect(url_for("admin.admin_sections"))
        conn.execute("UPDATE sections SET is_published = 1 WHERE semester = ?", (semester,))
        conn.commit()
    finally:
        conn.close()
    flash("Semester sections published.", "success")
    return redirect(url_for("admin.admin_sections"))

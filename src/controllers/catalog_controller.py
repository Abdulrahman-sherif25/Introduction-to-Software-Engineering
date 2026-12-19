from flask import Blueprint, flash, redirect, render_template, request, url_for

from controllers.auth_controller import login_required
from repositories import CourseRepository, SectionRepository

catalog_bp = Blueprint("catalog", __name__)
course_repo = CourseRepository()
section_repo = SectionRepository()


@catalog_bp.route("/catalog")
@login_required
def catalog_list():
    search_text = request.args.get("q", "").strip()
    credit_hours = request.args.get("credits", "").strip()
    courses = course_repo.list_active(search_text, credit_hours)
    credit_options = course_repo.list_credit_hours()
    return render_template(
        "catalog.html",
        courses=courses,
        search_text=search_text,
        credit_hours=credit_hours,
        credit_options=credit_options,
    )


@catalog_bp.route("/course/<int:course_id>")
@login_required
def course_detail(course_id):
    course = course_repo.get_by_id(course_id)
    if course is None:
        flash("Course not found.", "error")
        return redirect(url_for("catalog.catalog_list"))
    sections = section_repo.list_for_course(course_id)
    return render_template("course_detail.html", course=course, sections=sections)

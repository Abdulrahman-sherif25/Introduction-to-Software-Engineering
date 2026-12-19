from flask import Blueprint, flash, redirect, render_template, request, url_for

from controllers.auth_controller import login_required
from models.course_model import get_all_courses, get_course_by_id, get_credit_hours
from models.section_model import get_sections_for_course

catalog_bp = Blueprint("catalog", __name__)


@catalog_bp.route("/catalog")
@login_required
def catalog_list():
    search_text = request.args.get("q", "").strip()
    credit_hours = request.args.get("credits", "").strip()
    courses = get_all_courses(search_text, credit_hours)
    credit_options = get_credit_hours()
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
    course = get_course_by_id(course_id)
    if course is None:
        flash("Course not found.", "error")
        return redirect(url_for("catalog.catalog_list"))
    sections = get_sections_for_course(course_id)
    return render_template("course_detail.html", course=course, sections=sections)

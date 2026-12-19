from flask import Blueprint, flash, redirect, render_template, request, session, url_for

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
    department = request.args.get("dept", "").strip().upper()
    courses = course_repo.list_active(search_text, credit_hours, department)
    credit_options = course_repo.list_credit_hours()
    department_options = course_repo.list_departments()
    return render_template(
        "catalog.html",
        courses=courses,
        search_text=search_text,
        credit_hours=credit_hours,
        department=department,
        credit_options=credit_options,
        department_options=department_options,
    )


@catalog_bp.route("/course/<int:course_id>")
@login_required
def course_detail(course_id):
    course = course_repo.get_by_id(course_id)
    if course is None:
        flash("Course not found.", "error")
        return redirect(url_for("catalog.catalog_list"))
    sections = section_repo.list_for_course(course_id)
    wishlisted = False
    if session.get("role") == "student":
        wishlisted = course_repo.is_wishlisted(session["user_id"], course_id)
    return render_template(
        "course_detail.html",
        course=course,
        sections=sections,
        wishlisted=wishlisted,
    )


@catalog_bp.route("/wishlist")
@login_required
def wishlist():
    if session.get("role") != "student":
        flash("Only students have a course wishlist.", "error")
        return redirect(url_for("catalog.catalog_list"))
    courses = course_repo.list_wishlist_for_student(session["user_id"])
    return render_template("wishlist.html", courses=courses)


@catalog_bp.route("/wishlist/add/<int:course_id>", methods=["POST"])
@login_required
def add_wishlist(course_id):
    if session.get("role") != "student":
        flash("Only students can bookmark courses.", "error")
        return redirect(url_for("catalog.catalog_list"))
    if course_repo.get_by_id(course_id) is None:
        flash("Course not found.", "error")
        return redirect(url_for("catalog.catalog_list"))
    added = course_repo.add_to_wishlist(session["user_id"], course_id)
    flash("Course added to your wishlist." if added else "Course is already in your wishlist.", "success" if added else "error")
    return redirect(url_for("catalog.course_detail", course_id=course_id))


@catalog_bp.route("/wishlist/remove/<int:course_id>", methods=["POST"])
@login_required
def remove_wishlist(course_id):
    if session.get("role") != "student":
        flash("Only students can modify a wishlist.", "error")
        return redirect(url_for("catalog.catalog_list"))
    course_repo.remove_from_wishlist(session["user_id"], course_id)
    flash("Course removed from your wishlist.", "success")
    return redirect(url_for("catalog.wishlist"))

from flask import Blueprint, current_app, flash, redirect, render_template, session, url_for

from controllers.auth_controller import login_required
from repositories import PlanRepository, SectionRepository
from services.planner_service import check_credit_hour_cap

plan_bp = Blueprint("plan", __name__)
plan_repo = PlanRepository()
section_repo = SectionRepository()


def student_only():
    if session.get("role") != "student":
        flash("Only students can use the semester plan.", "error")
        return False
    return True


@plan_bp.route("/plan")
@login_required
def view_plan():
    if not student_only():
        return redirect(url_for("catalog.catalog_list"))
    plan = plan_repo.get_or_create(session["user_id"])
    sections = plan_repo.get_plan_sections(plan["id"])
    total_credits = plan_repo.get_total_credits(plan["id"])
    max_credits = current_app.config.get("MAX_SEMESTER_CREDITS", 18)
    exceeds_cap, cap_warning = check_credit_hour_cap(total_credits, max_credits)
    return render_template(
        "plan.html",
        plan=plan,
        sections=sections,
        total_credits=total_credits,
        max_credits=max_credits,
        exceeds_cap=exceeds_cap,
        cap_warning=cap_warning,
    )


@plan_bp.route("/plan/add/<int:section_id>", methods=["POST"])
@login_required
def add_section(section_id):
    if not student_only():
        return redirect(url_for("catalog.catalog_list"))
    section = section_repo.get_by_id(section_id)
    if section is None:
        flash("Section not found.", "error")
        return redirect(url_for("plan.view_plan"))
    plan = plan_repo.get_or_create(session["user_id"])
    added = plan_repo.add_section(plan["id"], section_id)
    if added:
        flash("Section added to your plan.", "success")
    else:
        flash("This section is already in your plan.", "error")
    return redirect(url_for("plan.view_plan"))


@plan_bp.route("/plan/remove/<int:section_id>", methods=["POST"])
@login_required
def remove_section(section_id):
    if not student_only():
        return redirect(url_for("catalog.catalog_list"))
    plan = plan_repo.get_or_create(session["user_id"])
    plan_repo.remove_section(plan["id"], section_id)
    flash("Section removed from your plan.", "success")
    return redirect(url_for("plan.view_plan"))

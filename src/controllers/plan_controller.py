from flask import Blueprint, flash, redirect, render_template, session, url_for

from controllers.auth_controller import login_required
from models.plan_model import (
    add_section_to_plan,
    get_or_create_plan,
    get_plan_sections,
    get_total_credits,
    remove_section_from_plan,
)
from models.section_model import get_section_by_id

plan_bp = Blueprint("plan", __name__)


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
    plan = get_or_create_plan(session["user_id"])
    sections = get_plan_sections(plan["id"])
    total_credits = get_total_credits(plan["id"])
    return render_template(
        "plan.html",
        plan=plan,
        sections=sections,
        total_credits=total_credits,
    )


@plan_bp.route("/plan/add/<int:section_id>", methods=["POST"])
@login_required
def add_section(section_id):
    if not student_only():
        return redirect(url_for("catalog.catalog_list"))
    section = get_section_by_id(section_id)
    if section is None:
        flash("Section not found.", "error")
        return redirect(url_for("plan.view_plan"))
    plan = get_or_create_plan(session["user_id"])
    added = add_section_to_plan(plan["id"], section_id)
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
    plan = get_or_create_plan(session["user_id"])
    remove_section_from_plan(plan["id"], section_id)
    flash("Section removed from your plan.", "success")
    return redirect(url_for("plan.view_plan"))

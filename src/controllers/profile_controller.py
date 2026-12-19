from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from controllers.auth_controller import login_required
from models.user_model import create_profile, get_profile, get_user_by_id, update_profile

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/profile", methods=["GET", "POST"])
@login_required
def view_profile():
    user_id = session["user_id"]
    user = get_user_by_id(user_id)
    profile = get_profile(user_id)

    if profile is None:
        create_profile(user_id)
        profile = get_profile(user_id)

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        student_number = request.form.get("student_number", "").strip()
        program = request.form.get("program", "").strip()
        level = request.form.get("level", "").strip()

        if full_name == "":
            flash("Full name is required.", "error")
            return render_template("profile.html", user=user, profile=profile)

        update_profile(user_id, full_name, student_number, program, level)
        session["full_name"] = full_name
        flash("Profile updated.", "success")
        return redirect(url_for("profile.view_profile"))

    return render_template("profile.html", user=user, profile=profile)

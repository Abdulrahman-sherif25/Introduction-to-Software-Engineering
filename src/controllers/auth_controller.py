from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from repositories import UserRepository

auth_bp = Blueprint("auth", __name__)
user_repo = UserRepository()


def is_valid_email(email):
    if "@" not in email:
        return False
    parts = email.split("@")
    if len(parts) != 2:
        return False
    if parts[0] == "" or parts[1] == "":
        return False
    if "." not in parts[1]:
        return False
    return True


def login_required(view_function):
    @wraps(view_function)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view_function(*args, **kwargs)

    return wrapped


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if full_name == "" or email == "" or password == "":
            flash("All fields are required.", "error")
            return render_template("register.html")

        if not is_valid_email(email):
            flash("Please enter a valid email address.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("register.html")

        if user_repo.find_by_email(email) is not None:
            flash("This email is already used.", "error")
            return render_template("register.html")

        user_repo.create_user(full_name, email, password, "student")
        flash("Account created. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = user_repo.find_by_email(email)
        if user is None or not user_repo.verify_password(user, password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["full_name"] = user["full_name"]
        flash("Welcome back, " + user["full_name"] + ".", "success")
        return redirect(url_for("catalog.catalog_list"))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"))

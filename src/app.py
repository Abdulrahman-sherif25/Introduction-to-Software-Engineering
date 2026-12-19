import os

from flask import Flask, redirect, session, url_for

from config import SECRET_KEY
from controllers.admin_controller import admin_bp
from controllers.auth_controller import auth_bp
from controllers.catalog_controller import catalog_bp
from controllers.plan_controller import plan_bp
from controllers.profile_controller import profile_bp
from controllers.phase5_routes import phase5_bp
from database import init_db

app = Flask(__name__, template_folder="views", static_folder="static")
app.config["SECRET_KEY"] = SECRET_KEY

app.register_blueprint(auth_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(catalog_bp)
app.register_blueprint(plan_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(phase5_bp)


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("catalog.catalog_list"))
    return redirect(url_for("auth.login"))


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)

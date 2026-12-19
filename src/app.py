import os

from flask import Flask, redirect, session, url_for

from config import CONFIG_MAP, TestingConfig
from controllers.academic_controller import academic_bp
from controllers.admin_controller import admin_bp
from controllers.auth_controller import auth_bp
from controllers.catalog_controller import catalog_bp
from controllers.plan_controller import plan_bp
from controllers.profile_controller import profile_bp
from database import init_db


def create_app(config_name=None, test_config=None):
    env_name = (config_name or os.environ.get("FLASK_ENV") or "production").strip().lower()
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["production"])

    flask_app = Flask(__name__, template_folder="views", static_folder="static")
    flask_app.config.from_object(config_cls)
    if env_name == "testing" and not (test_config and "DATABASE_PATH" in test_config):
        flask_app.config["DATABASE_PATH"] = TestingConfig.build_database_path()
    if test_config:
        flask_app.config.update(test_config)

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(profile_bp)
    flask_app.register_blueprint(catalog_bp)
    flask_app.register_blueprint(plan_bp)
    flask_app.register_blueprint(admin_bp)
    flask_app.register_blueprint(academic_bp)

    @flask_app.route("/")
    def index():
        if "user_id" in session:
            return redirect(url_for("catalog.catalog_list"))
        return redirect(url_for("auth.login"))

    with flask_app.app_context():
        init_db(
            database_path=flask_app.config["DATABASE_PATH"],
            schema_path=flask_app.config["SCHEMA_PATH"],
            seed_path=flask_app.config["SEED_PATH"],
        )

    return flask_app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=app.config["DEBUG"])

"""Grade Management System - Flask application factory."""
from flask import Flask, redirect, render_template, session, url_for
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
csrf = CSRFProtect()


def create_app(config_object="config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    from . import models  # noqa: F401  (register models for migrations)
    from .auth import bp as auth_bp, load_current_user
    from .student import bp as student_bp
    from .professor import bp as professor_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(professor_bp)

    app.before_request(load_current_user)

    @app.route("/")
    def index():
        role = session.get("role")
        if role == "professeur":
            return redirect(url_for("professor.dashboard"))
        if role == "etudiant":
            return redirect(url_for("student.grades"))
        return redirect(url_for("auth.login"))

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'",
        )
        # Pages with grades must not be cached by the browser (shared PCs at school)
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        return render_template("errors/400.html", reason=e.description), 400

    @app.route("/health")
    def health():
        return {"status": "ok"}

    from .seed import register_cli
    register_cli(app)

    return app

"""Login / logout for students and professors (US01, US03, US07, US12)."""
from urllib.parse import urlparse

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from . import db
from .models import ROLE_PROFESSEUR, Utilisateur
from .security import hash_password, needs_rehash, verify_password

bp = Blueprint("auth", __name__)

GENERIC_LOGIN_ERROR = "Invalid email or password."


def load_current_user():
    """Runs before every request: puts the logged-in user (or None) in g.user."""
    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        user = db.session.get(Utilisateur, user_id)
        if user is None or user.role != session.get("role"):
            session.clear()
        else:
            g.user = user


def _home_for(user):
    if user.role == ROLE_PROFESSEUR:
        return url_for("professor.dashboard")
    return url_for("student.grades")


def _safe_next(target: str | None) -> str | None:
    """Only allow local redirects (prevents open-redirect attacks)."""
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith("/") or target.startswith("//"):
        return None
    return target


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(_home_for(g.user))

    email = ""
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return render_template("auth/login.html", email=email), 400

        user = db.session.execute(
            db.select(Utilisateur).filter_by(email=email)
        ).scalar_one_or_none()

        if not verify_password(user.mot_de_passe_hash if user else None, password):
            flash(GENERIC_LOGIN_ERROR, "error")
            return render_template("auth/login.html", email=email), 401

        if needs_rehash(user.mot_de_passe_hash):
            user.mot_de_passe_hash = hash_password(password)
            db.session.commit()

        # New session on login (prevents session fixation)
        next_url = _safe_next(request.args.get("next"))
        session.clear()
        session.permanent = True
        session["user_id"] = user.id_utilisateur
        session["role"] = user.role
        flash(f"Welcome, {user.prenom}!", "success")

        if next_url:
            return redirect(next_url)
        return redirect(_home_for(user))

    return render_template("auth/login.html", email=email)


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))

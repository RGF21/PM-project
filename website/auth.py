"""auth.py - passwords, login state and access checks.

"session" is a small box of data that Flask keeps for each visitor
(inside a signed cookie). We store the id of the logged-in user in it.

Rule "one account, one PC": at login we create a random token and save it
both in the session and in the database (utilisateur.jeton_session).
If the same account logs in on another PC, the database gets a new token,
so the old PC no longer matches and is logged out on its next click.
"""
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from flask import abort, flash, redirect, session, url_for

from main import get_function

# Session token functions. Each one is a file under website/functions/
# (save is in edit/, clear is in remove/, get_user_by_id is in get/).
clear_session_token = get_function("clear_session_token")
get_user_by_id = get_function("get_user_by_id")
save_session_token = get_function("save_session_token")

# The tool that hashes passwords (Argon2id, with a random salt).
password_hasher = PasswordHasher()

ROLE_STUDENT = "etudiant"
ROLE_PROFESSOR = "professeur"
ROLE_ADMIN = "admin"


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------

# Turns a password into a "hash": a scrambled text that cannot be turned back.
# We store the hash in the database, never the real password.
def hash_password(password):
    return password_hasher.hash(password)


# Checks if a typed password matches the stored hash. Returns True or False.
def check_password(password, stored_hash):
    if not stored_hash:
        return False
    try:
        return password_hasher.verify(stored_hash, password)
    except (VerificationError, InvalidHashError):
        return False


# ---------------------------------------------------------------------------
# Who is logged in?
# ---------------------------------------------------------------------------

# Returns the logged-in user (a dictionary) or None if nobody is logged in.
def get_logged_in_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    user = get_user_by_id(user_id)
    if user is None or user["role"] != session.get("role"):
        session.clear()
        return None
    # Another PC logged in to this account after us: this PC is logged out.
    if user["jeton_session"] is None or user["jeton_session"] != session.get("jeton_session"):
        session.clear()
        flash("You were logged out because this account logged in on another PC.", "error")
        return None
    return user


# Logs the user in: starts a fresh session and remembers who the user is.
# A new token replaces the old one, so another PC on this account is logged out.
def log_user_in(user):
    jeton = secrets.token_hex(32)
    save_session_token(user["id_utilisateur"], jeton)
    session.clear()
    session.permanent = True
    session["user_id"] = user["id_utilisateur"]
    session["role"] = user["role"]
    session["nom_complet"] = user["nom_complet"]
    session["jeton_session"] = jeton


# Logs the user out: removes our token from the database and empties the session.
def log_user_out():
    user_id = session.get("user_id")
    jeton = session.get("jeton_session")
    if user_id is not None and jeton:
        clear_session_token(user_id, jeton)
    session.clear()


# True if the user is a student.
def is_student(user):
    return user["role"] == ROLE_STUDENT


# True if the user is a professor.
def is_professor(user):
    return user["role"] == ROLE_PROFESSOR


# True if the user is an admin.
def is_admin(user):
    return user["role"] == ROLE_ADMIN


# Returns the home page address of this user (depends on the role).
def home_url(user):
    if is_admin(user):
        return url_for("admin_users")
    if is_professor(user):
        return url_for("dashboard")
    return url_for("my_grades")


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------

# Checks that the user may open a page reserved for "role".
#   - nobody logged in  -> returns a redirect to the login page
#   - wrong role        -> stops with error 403 (access denied)
#   - everything is OK  -> returns None
def check_access(user, role):
    if user is None:
        return redirect(url_for("login"))
    if user["role"] != role:
        abort(403)
    return None

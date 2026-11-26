"""Password hashing (Argon2id) and access-control decorators."""
from functools import wraps

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from flask import abort, g, redirect, request, url_for

# argon2-cffi defaults to Argon2id with OWASP-compliant parameters and a random salt.
_ph = PasswordHasher()

# Used to keep login timing similar when the e-mail does not exist.
_DUMMY_HASH = _ph.hash("not-a-real-password")


def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(stored_hash: str | None, plain: str) -> bool:
    try:
        return _ph.verify(stored_hash or _DUMMY_HASH, plain) and stored_hash is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(stored_hash: str) -> bool:
    return _ph.check_needs_rehash(stored_hash)


def login_required(view):
    """US06: unauthenticated users are redirected to the login page."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(role: str):
    """US06/US07: a logged-in user with the wrong role gets 403 Forbidden."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.user.role != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator

"""Password hashing and input validation."""
from decimal import Decimal

from app.security import hash_password, verify_password
from app.validation import parse_grade


def test_hash_is_argon2id_and_salted():
    h1 = hash_password("Secret123!")
    h2 = hash_password("Secret123!")
    assert h1.startswith("$argon2id$")
    assert h1 != h2                      # random salt
    assert "Secret123!" not in h1


def test_verify_password():
    h = hash_password("Secret123!")
    assert verify_password(h, "Secret123!")
    assert not verify_password(h, "wrong")
    assert not verify_password(None, "anything")
    assert not verify_password("not-a-hash", "anything")


def test_passwords_not_stored_in_plain_text(app):
    from app import db
    from app.models import Utilisateur
    for u in db.session.execute(db.select(Utilisateur)).scalars():
        assert u.mot_de_passe_hash.startswith("$argon2id$")


def test_parse_grade():
    assert parse_grade("14") == (Decimal("14.00"), None)
    assert parse_grade("14,5") == (Decimal("14.50"), None)
    assert parse_grade("0")[1] is None and parse_grade("20")[1] is None
    for bad in ["", "abc", "-1", "20.5", "21", "12.345", "nan", "inf"]:
        value, error = parse_grade(bad)
        assert value is None and error, bad

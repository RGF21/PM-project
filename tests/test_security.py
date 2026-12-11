"""Password hashing and input validation."""
from website.auth import check_password, hash_password
from website.functions.db import run_query
from website.validation import check_comment, check_grade, to_int


def test_hash_is_argon2id_and_salted():
    h1 = hash_password("Secret123!")
    h2 = hash_password("Secret123!")
    assert h1.startswith("$argon2id$")
    assert h1 != h2                      # random salt
    assert "Secret123!" not in h1


def test_check_password():
    h = hash_password("Secret123!")
    assert check_password("Secret123!", h)
    assert not check_password("wrong", h)
    assert not check_password("anything", None)
    assert not check_password("anything", "not-a-hash")


def test_passwords_not_stored_in_plain_text(app):
    for user in run_query("SELECT mot_de_passe_hash FROM utilisateur"):
        assert user["mot_de_passe_hash"].startswith("$argon2id$")


def test_check_grade():
    assert check_grade("14") == (14.0, None)
    assert check_grade("14,5") == (14.5, None)
    assert check_grade("0")[1] is None and check_grade("20")[1] is None
    for bad in ["", "abc", "-1", "20.5", "21", "12.345", "nan", "inf"]:
        value, error = check_grade(bad)
        assert value is None and error, bad


def test_check_comment():
    assert check_comment("  nice  ") == ("nice", None)
    assert check_comment("   ") == (None, None)
    assert check_comment("x" * 1001)[1] is not None


def test_to_int():
    assert to_int("12") == 12
    assert to_int("abc") is None
    assert to_int(None) is None

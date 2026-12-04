"""validation.py - checks the text typed in the forms.

Each function returns TWO things: the clean value and an error message.
If everything is fine the error message is None.
"""
import math

COMMENT_MAX_LENGTH = 1000


# Checks a grade typed by the professor: a number from 0 to 20, max 2 decimals.
# Accepts "14", "14.5" and "14,5".
def check_grade(text):
    text = (text or "").strip().replace(",", ".")
    if text == "":
        return None, "The grade is required."
    try:
        value = float(text)
    except ValueError:
        return None, "The grade must be a number (e.g. 14 or 14.5)."
    if math.isnan(value) or math.isinf(value):
        return None, "The grade must be a number (e.g. 14 or 14.5)."
    if value < 0 or value > 20:
        return None, "The grade must be between 0 and 20."
    if round(value, 2) != value:
        return None, "The grade can have at most 2 decimal places."
    return value, None


# Checks the optional comment (max 1000 characters). Empty comment becomes None.
def check_comment(text):
    text = (text or "").strip()
    if len(text) > COMMENT_MAX_LENGTH:
        return None, "The comment must not exceed 1000 characters."
    if text == "":
        return None, None
    return text, None


# Turns text into a whole number. Returns None if it is not a number.
def to_int(text):
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


PASSWORD_MIN_LENGTH = 8


# Checks a required text field (name, class...): not empty, not too long.
def check_text(text, label, max_length=100):
    text = (text or "").strip()
    if text == "":
        return None, label + " is required."
    if len(text) > max_length:
        return None, label + " must not exceed %d characters." % max_length
    return text, None


# Checks an e-mail address (very simple: something@something.something).
def check_email(text):
    text = (text or "").strip().lower()
    if text == "":
        return None, "The email is required."
    if len(text) > 255 or " " in text or "@" not in text or "." not in text.split("@")[-1]:
        return None, "The email is not valid (e.g. name@school.lu)."
    return text, None


# Checks a new password: at least 8 characters.
def check_new_password(text):
    text = text or ""
    if len(text) < PASSWORD_MIN_LENGTH:
        return None, "The password must have at least %d characters." % PASSWORD_MIN_LENGTH
    if len(text) > 200:
        return None, "The password must not exceed 200 characters."
    return text, None

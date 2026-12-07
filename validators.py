"""
utils/validators.py
--------------------
Small, dependency-free validation helpers used by app.py before we trust
anything a user typed into a form. Keeping these in one place makes it
easy to see everywhere we protect the app from bad input.
"""

import re

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# A URL must at least look like "something.something" with no spaces to
# be worth running through the model. This is intentionally lenient
# (users often paste URLs without "http://") — feature_extraction.py
# fixes up the scheme for us afterwards.
URL_PATTERN = re.compile(
    r"^(https?://)?"                       # optional scheme
    r"([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}"        # domain.tld
    r"(:\d+)?"                              # optional port
    r"(/[^\s]*)?$"                          # optional path/query
)


def is_valid_url(value: str) -> bool:
    if not value or len(value.strip()) == 0:
        return False
    value = value.strip()
    if " " in value:
        return False
    if len(value) > 2048:
        return False
    return bool(URL_PATTERN.match(value))


def is_valid_email(value: str) -> bool:
    return bool(value) and bool(EMAIL_PATTERN.match(value.strip()))


def is_valid_username(value: str) -> bool:
    return bool(value) and bool(re.match(r"^[a-zA-Z0-9_]{3,20}$", value.strip()))


def password_strength_errors(password: str) -> list:
    """Returns a list of human-readable problems with the password.
    Empty list means the password is acceptable."""
    errors = []
    if not password or len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if password and not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter.")
    if password and not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter.")
    if password and not re.search(r"[0-9]", password):
        errors.append("Password must contain at least one number.")
    return errors


def is_non_empty(value: str, max_len: int = 5000) -> bool:
    return bool(value) and 0 < len(value.strip()) <= max_len

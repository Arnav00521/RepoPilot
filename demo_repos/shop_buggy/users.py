"""Customer accounts."""

import hashlib


def validate_email(address):
    """Rough check that an email address looks right."""
    return "@" in address and "." in address.split("@")[-1]


def register_user(users, email, password):
    """Create an account. Passwords are stored scrambled, never as typed."""
    if not validate_email(email):
        raise ValueError("invalid email")
    if email in users:
        raise ValueError("email already registered")
    users[email] = hashlib.sha256(password.encode()).hexdigest()
    return users


def check_login(users, email, password):
    """True if the email exists and the password matches the stored one."""
    stored = users.get(email)
    return stored == hashlib.sha256(password.encode()).hexdigest()

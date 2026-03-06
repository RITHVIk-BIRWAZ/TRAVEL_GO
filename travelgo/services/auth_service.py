"""
Auth Service - password hashing and session helpers.
"""
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session


def hash_password(plain: str) -> str:
    return generate_password_hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return check_password_hash(hashed, plain)


def login_user(user: dict):
    session['user_email'] = user['email']
    session['user_name'] = user['name']


def logout_user():
    session.clear()


def current_user() -> dict | None:
    email = session.get('user_email')
    if not email:
        return None
    return {'email': email, 'name': session.get('user_name', '')}


def is_logged_in() -> bool:
    return 'user_email' in session

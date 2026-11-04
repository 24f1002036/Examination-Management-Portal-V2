from functools import wraps
from flask import session, jsonify


def role_required(role):
    """Route is allowed only for the specified role."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                return jsonify(error="Not allowed"), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator


def me():
    return session.get("user_id")

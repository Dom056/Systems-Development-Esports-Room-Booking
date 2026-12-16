from datetime import timedelta
from functools import wraps
from flask import request, jsonify, g, current_app
from firebase_admin import auth, exceptions
from app.repositories.user_repository import get_user_by_firebase_uid
import hmac
import os

SESSION_COOKIE = "firebase_session"
CSRF_COOKIE = "csrf_token"
SESSION_DURATION = timedelta(days=7)  # Session duration of 7 days

def cookie_secure():
    return os.getenv("COOKIE_SECURE", "true").lower() not in {"false", "0", "no"}

# validates the CSRF token.
def valid_csrf_token():
    cookie_token = request.cookies.get(CSRF_COOKIE)
    header_token = request.headers.get("X-CSRF-Token")

    return bool(
        cookie_token
        and header_token
        and hmac.compare_digest(cookie_token, header_token)
    )

# To prevent CSRF attacks by checking for valid CSRF token
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        session_cookie = request.cookies.get(SESSION_COOKIE)

        if not session_cookie:
            return jsonify({"error": "Authentication required"}), 401

        try:
            decoded = auth.verify_session_cookie(
                session_cookie,
                check_revoked=True
            )

        except (
            auth.InvalidSessionCookieError,
            auth.ExpiredSessionCookieError,
            auth.RevokedSessionCookieError,
            auth.UserDisabledError
        ):
            response = jsonify({"error": "Invalid or expired session"})
            response.delete_cookie(SESSION_COOKIE, path="/")
            return response, 401

        except exceptions.FirebaseError:
            return jsonify({"error": "Authentication service unavailable"}), 503

        g.uid = decoded["uid"]
        g.firebase_user = decoded

        try:
            user = get_user_by_firebase_uid(g.uid)

            if user is None:
                return jsonify({"error": "User account not found"}), 403

            g.user_id = user["user_id"]
            g.is_admin = user["role_name"] == "admin"
            g.user = user

        except Exception:
            current_app.logger.exception("Failed to retrieve authenticated user")
            return jsonify({"error": "Unable to retrieve user"}), 500

        return view(*args, **kwargs)

    return wrapped

# Ensures that user has admin privileges to access certain routes.
def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not g.is_admin:
            return jsonify({"error": "Administrator access required"}), 403

        return view(*args, **kwargs)

    return wrapped
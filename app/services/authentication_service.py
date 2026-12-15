from datetime import timedelta
from functools import wraps
from flask import request, jsonify, g
from firebase_admin import auth, exceptions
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

        return view(*args, **kwargs)

    return wrapped
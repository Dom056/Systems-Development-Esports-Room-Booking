from flask import Blueprint, jsonify, request, g
from firebase_admin import auth, exceptions
import secrets
import time

from app.services.authentication_service import (
    SESSION_COOKIE,
    CSRF_COOKIE,
    SESSION_DURATION,
    cookie_secure,
    valid_csrf_token,
    login_required
)

authentication_api = Blueprint("authentication_api", __name__, url_prefix="/api")

# generates CSRF token and sets as a secure cookie for the frontend 
@authentication_api.route("/csrf", methods=["GET"])
def get_csrf_token():
    csrf_token = request.cookies.get(CSRF_COOKIE) or secrets.token_urlsafe(32)

    response = jsonify({"csrfToken": csrf_token})

    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        httponly=True,
        secure=cookie_secure(),
        samesite="Lax",
        max_age=int(SESSION_DURATION.total_seconds()),
        path="/"
    )

    return response

# Login endpoint that verifies an ID token and creates a session. 
@authentication_api.route("/session/login", methods=["POST"])
def login():
    if not valid_csrf_token():
        return jsonify({"error": "Invalid CSRF token"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    id_token = data.get("idToken")

    if not isinstance(id_token, str) or not id_token:
        return jsonify({"error": "ID token required"}), 400

    try:
        decoded = auth.verify_id_token(id_token, check_revoked=True)

        if time.time() - decoded["auth_time"] > 300:
            return jsonify({"error": "Recent sign-in required"}), 401

        session_cookie = auth.create_session_cookie(
            id_token,
            expires_in=SESSION_DURATION
        )

    except (
        auth.InvalidIdTokenError,
        auth.ExpiredIdTokenError,
        auth.RevokedIdTokenError,
        auth.UserDisabledError
    ):
        return jsonify({"error": "Invalid authentication token"}), 401

    except exceptions.FirebaseError:
        return jsonify({"error": "Authentication service unavailable"}), 503

    if isinstance(session_cookie, bytes):
        session_cookie = session_cookie.decode("utf-8")

    response = jsonify({"message": "Successfully logged in"})

    response.set_cookie(
        SESSION_COOKIE,
        session_cookie,
        httponly=True,
        secure=cookie_secure(),
        samesite="Lax",
        max_age=int(SESSION_DURATION.total_seconds()),
        path="/"
    )

    return response

# Logout endpoint that clears the session cookie.
@authentication_api.route("/session/logout", methods=["POST"])
def logout():
    if not valid_csrf_token():
        return jsonify({"error": "Invalid CSRF token"}), 403

    response = jsonify({"message": "Successfully logged out"})
    response.delete_cookie(SESSION_COOKIE, path="/")

    return response

# Endpoint to get the current authenticated user's information.
@authentication_api.route("/me", methods=["GET"])
@login_required
def get_current_user():
    return jsonify({
        "uid": g.uid,
        "name": g.firebase_user.get("name"),
        "email": g.firebase_user.get("email"),
        "picture": g.firebase_user.get("picture")
    })
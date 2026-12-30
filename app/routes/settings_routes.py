from flask import Blueprint, jsonify, current_app, request
from app.repositories.settings_repository import get_booking_settings
from app.services.authentication_service import login_required, admin_required, valid_csrf_token
from app.services.settings_service import (
    change_booking_settings,
    SettingsValidationError,
    SettingsNotFoundError
)

settings_api = Blueprint("settings_api", __name__, url_prefix="/api/settings")


@settings_api.route("", methods=["GET"])
@login_required
def get_settings():
    try:
        settings = get_booking_settings()

        if settings is None:
            return jsonify({"error": "Booking settings not found"}), 404

        settings["opening_time"] = settings["opening_time"].strftime("%H:%M")
        settings["closing_time"] = settings["closing_time"].strftime("%H:%M")

        return jsonify(settings), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve booking settings")
        return jsonify({"error": "Failed to retrieve booking settings"}), 500

# Updates the booking settings, restricted to admin users.
@settings_api.route("", methods=["PUT"])
@admin_required
def update_settings():
    if not valid_csrf_token():
        return jsonify({"error": "Invalid CSRF token"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    try:
        settings = change_booking_settings(data)

        settings["opening_time"] = settings["opening_time"].strftime("%H:%M")
        settings["closing_time"] = settings["closing_time"].strftime("%H:%M")

        return jsonify(settings), 200

    except SettingsValidationError as error:
        return jsonify({"error": str(error)}), 400

    except SettingsNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except Exception:
        current_app.logger.exception("Failed to update booking settings")
        return jsonify({"error": "Unable to update booking settings"}), 500
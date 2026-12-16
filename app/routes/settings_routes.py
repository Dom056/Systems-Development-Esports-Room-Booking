from flask import Blueprint, jsonify, current_app
from app.repositories.settings_repository import get_booking_settings
from app.services.authentication_service import login_required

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
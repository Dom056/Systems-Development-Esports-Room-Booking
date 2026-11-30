from flask import Blueprint, jsonify, current_app
from app.repositories.booking_repository import get_all_bookings

booking_api = Blueprint("booking_api", __name__, url_prefix="/api/bookings")


@booking_api.route("", methods=["GET"])
def get_bookings():
    try:
        bookings = get_all_bookings()

        for booking in bookings:
            booking["start_time"] = booking["start_time"].isoformat()
            booking["end_time"] = booking["end_time"].isoformat()

        return jsonify(bookings), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve bookings")
        return jsonify({"error": "Failed to retrieve bookings"}), 500
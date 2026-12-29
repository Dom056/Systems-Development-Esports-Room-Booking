from flask import Blueprint, jsonify, current_app, request, g
from app.repositories.booking_repository import get_all_bookings, get_user_bookings
from datetime import datetime

from app.services.booking_service import (
    create_booking,
    cancel_booking,
    BookingValidationError,
    BookingPermissionError,
    BookingConflictError,
    BookingNotFoundError,
    modify_booking
)

from app.services.authentication_service import (
    login_required,
    valid_csrf_token
)

booking_api = Blueprint("booking_api", __name__, url_prefix="/api/bookings")

# Retrieves all bookings from the database.
@booking_api.route("", methods=["GET"])
@login_required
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

# Creates a new booking 
@booking_api.route("", methods=["POST"])
@login_required
def add_booking():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400
    
    if not valid_csrf_token():
        return jsonify({"error": "Invalid CSRF token"}), 403
    try:
        start_time = datetime.fromisoformat(data.get("start_time", ""))
        end_time = datetime.fromisoformat(data.get("end_time", ""))

        booking_id = create_booking(
            user_id=g.user_id,
            booking_type=data.get("booking_type"),
            title=data.get("title"),
            start_time=start_time,
            end_time=end_time,
            pc_ids=data.get("pc_ids", []),
            is_admin=g.is_admin
        )

        return jsonify({
            "message": "Booking created successfully",
            "booking_id": booking_id
        }), 201

    except BookingValidationError as error:
        return jsonify({"error": str(error)}), 400

    except BookingPermissionError as error:
        return jsonify({"error": str(error)}), 403

    except BookingConflictError as error:
        return jsonify({"error": str(error)}), 409

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid or missing date/time"}), 400

    except Exception:
        current_app.logger.exception("Failed to create booking")
        return jsonify({"error": "Failed to create booking"}), 500

# Cancels a booking by its ID. Only the user who created the booking or an admin can cancel it.
@booking_api.route("/<int:booking_id>", methods=["DELETE"])
@login_required
def remove_booking(booking_id):
    if not valid_csrf_token():
        return jsonify({"error": "Invalid CSRF token"}), 403

    try:
        cancel_booking(
            booking_id=booking_id,
            user_id=g.user_id,
            is_admin=g.is_admin
        )

        return jsonify({
            "message": "Booking cancelled successfully"
        }), 200

    except BookingNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except BookingValidationError as error:
        return jsonify({"error": str(error)}), 400

    except BookingPermissionError as error:
        return jsonify({"error": str(error)}), 403

    except BookingConflictError as error:
        return jsonify({"error": str(error)}), 409

    except Exception:
        current_app.logger.exception("Failed to cancel booking")
        return jsonify({"error": "Failed to cancel booking"}), 500

# Edits a booking by its ID
@booking_api.route("/<int:booking_id>", methods=["PUT"])
@login_required
def edit_booking(booking_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    if not valid_csrf_token():
        return jsonify({"error": "Invalid CSRF token"}), 403

    try:
        start_time = datetime.fromisoformat(data.get("start_time", ""))
        end_time = datetime.fromisoformat(data.get("end_time", ""))

        modify_booking(
            booking_id=booking_id,
            user_id=g.user_id,
            booking_type=data.get("booking_type"),
            title=data.get("title"),
            start_time=start_time,
            end_time=end_time,
            pc_ids=data.get("pc_ids", []),
            is_admin=g.is_admin
        )

        return jsonify({
            "message": "Booking modified successfully"
        }), 200

    except BookingNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except BookingValidationError as error:
        return jsonify({"error": str(error)}), 400

    except BookingPermissionError as error:
        return jsonify({"error": str(error)}), 403

    except BookingConflictError as error:
        return jsonify({"error": str(error)}), 409

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid or missing date/time"}), 400

    except Exception:
        current_app.logger.exception("Failed to modify booking")
        return jsonify({"error": "Failed to modify booking"}), 500

# Retrieves all current bookings for the user.
@booking_api.route("/me", methods=["GET"])
@login_required
def get_my_bookings():
    try:
        bookings = get_user_bookings(g.user_id)

        for booking in bookings:
            booking["start_time"] = booking["start_time"].isoformat()
            booking["end_time"] = booking["end_time"].isoformat()

        return jsonify(bookings), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve personal bookings")
        return jsonify({"error": "Unable to retrieve personal bookings"}), 500

# Retrieves booking history for the user, either completed or cancelled bookings.
@booking_api.route("/me/history", methods=["GET"])
@login_required
def get_my_booking_history():
    try:
        bookings = get_user_bookings(g.user_id, history=True)

        for booking in bookings:
            booking["start_time"] = booking["start_time"].isoformat()
            booking["end_time"] = booking["end_time"].isoformat()

        return jsonify(bookings), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve booking history")
        return jsonify({"error": "Unable to retrieve booking history"}), 500
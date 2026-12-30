from datetime import datetime
from flask import Blueprint, jsonify, current_app, request
from app.repositories.pc_repository import get_all_pcs, get_pc_availability
from app.services.authentication_service import login_required, admin_required, valid_csrf_token
from app.services.pc_service import (
    change_pc_status,
    PCValidationError,
    PCNotFoundError
)

pc_api = Blueprint("pc_api", __name__, url_prefix="/api/pcs")

# Retrieves all PCs from the database.
@pc_api.route("", methods=["GET"])
@login_required
def get_pcs():
    try:
        pcs = get_all_pcs()
        return jsonify(pcs), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve PCs")
        return jsonify({"error": "Failed to retrieve PCs"}), 500

# Checks the availability of PCs for a specific time period.
@pc_api.route("/availability", methods=["GET"])
@login_required
def check_availability():
    try:
        start_time = datetime.fromisoformat(
            request.args.get("start", "")
        )

        end_time = datetime.fromisoformat(
            request.args.get("end", "")
        )

        if start_time.tzinfo is None or end_time.tzinfo is None:
            return jsonify({
                "error": "Timezone information is required"
            }), 400

        if end_time <= start_time:
            return jsonify({
                "error": "End time must be after start time"
            }), 400

        pcs = get_pc_availability(start_time, end_time)

        return jsonify(pcs), 200

    except ValueError:
        return jsonify({
            "error": "Invalid or missing date/time"
        }), 400

    except Exception:
        current_app.logger.exception("Failed to check PC availability")

        return jsonify({
            "error": "Failed to check PC availability"
        }), 500

# Updates the operational status of a PC, only doable by admins.
@pc_api.route("/<int:pc_id>", methods=["PATCH"])
@admin_required
def update_pc(pc_id):
    if not valid_csrf_token():
        return jsonify({"error": "Invalid CSRF token"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    try:
        result = change_pc_status(
            pc_id,
            data.get("is_operational")
        )

        return jsonify(result), 200

    except PCValidationError as error:
        return jsonify({"error": str(error)}), 400

    except PCNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except Exception:
        current_app.logger.exception("Failed to update PC status")
        return jsonify({"error": "Unable to update PC status"}), 500
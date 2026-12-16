from datetime import datetime
from flask import Blueprint, jsonify, current_app, request
from app.repositories.pc_repository import get_all_pcs, get_pc_availability
from app.services.authentication_service import login_required

pc_api = Blueprint("pc_api", __name__, url_prefix="/api/pcs")


@pc_api.route("", methods=["GET"])
@login_required
def get_pcs():
    try:
        pcs = get_all_pcs()
        return jsonify(pcs), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve PCs")
        return jsonify({"error": "Failed to retrieve PCs"}), 500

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
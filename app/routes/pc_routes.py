from flask import Blueprint, jsonify, current_app
from app.repositories.pc_repository import get_all_pcs

pc_api = Blueprint("pc_api", __name__, url_prefix="/api/pcs")


@pc_api.route("", methods=["GET"])
def get_pcs():
    try:
        pcs = get_all_pcs()
        return jsonify(pcs), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve PCs")
        return jsonify({"error": "Failed to retrieve PCs"}), 500
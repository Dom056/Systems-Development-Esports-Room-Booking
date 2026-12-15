from flask import Blueprint, jsonify, current_app, render_template
from app.database.postgres import get_db_connection

main = Blueprint("main", __name__)


@main.route("/")
def home():
    return render_template("login_page.html")


@main.route("/sys-status/db")
def database_status():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.fetchone()

        return jsonify({
            "database": "PostgreSQL",
            "status": "connected"
        }), 200

    except Exception:
        current_app.logger.exception("Database connection failed")

        return jsonify({
            "database": "PostgreSQL",
            "status": "connection failed"
        }), 503

    finally:
        if connection is not None:
            connection.close()
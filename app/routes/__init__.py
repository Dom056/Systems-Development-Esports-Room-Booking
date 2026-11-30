from flask import Blueprint

main = Blueprint("main", __name__)


@main.route("/")
def home():
    return "Esports Room Booking System"
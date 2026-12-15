from flask import Flask
from dotenv import load_dotenv
from app.firebase import initialise_firebase
from app.routes.authentication_routes import authentication_api


def create_app():
    load_dotenv()

    app = Flask(__name__)
    initialise_firebase()

    from app.routes import main
    from app.routes.pc_routes import pc_api
    from app.routes.settings_routes import settings_api
    from app.routes.booking_routes import booking_api

    app.register_blueprint(main)
    app.register_blueprint(pc_api)
    app.register_blueprint(settings_api)
    app.register_blueprint(booking_api)
    app.register_blueprint(authentication_api)

    return app
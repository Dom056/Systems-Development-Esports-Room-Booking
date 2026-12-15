import firebase_admin
from firebase_admin import credentials
import os


def initialise_firebase():
    try:
        firebase_admin.get_app()
    except ValueError:
        credential_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        cred = credentials.Certificate(credential_path)
        firebase_admin.initialize_app(cred)
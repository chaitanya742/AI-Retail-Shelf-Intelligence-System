import os
import firebase_admin
from firebase_admin import credentials, firestore
from config.config import FIREBASE_KEY_PATH, USE_FIREBASE

class FirebaseClient:
    _db = None
    _initialized = False

    @classmethod
    def initialize(cls):
        if cls._initialized:
            return cls._db

        if not USE_FIREBASE:
            print("Firebase is disabled in configuration.")
            return None

        if not FIREBASE_KEY_PATH or not os.path.exists(FIREBASE_KEY_PATH):
            print("Firebase credentials file not found or not specified.")
            return None

        try:
            cred = credentials.Certificate(FIREBASE_KEY_PATH)
            firebase_admin.initialize_app(cred)
            cls._db = firestore.client()
            cls._initialized = True
            print("Firebase Firestore successfully initialized.")
        except Exception as e:
            print(f"Error initializing Firebase: {e}")
            cls._db = None

        return cls._db

    @classmethod
    def get_db(cls):
        if not cls._initialized:
            return cls.initialize()
        return cls._db

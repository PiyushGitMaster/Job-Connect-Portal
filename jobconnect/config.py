"""Application configuration for JobConnect."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key-in-production")

    # Database (SQLite file lives in /instance)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(BASE_DIR, "instance", "jobconnect.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Uploads
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB per request

    # Sessions / cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True

    # Display
    CURRENCY = "$"
    JOBS_PER_PAGE = 9

    # Load demo data automatically the first time the app starts on an empty DB
    AUTO_SEED = os.environ.get("AUTO_SEED", "1") == "1"

    # Optional external job API (Remotive, no key needed). The app works without it.
    EXTERNAL_API_ENABLED = os.environ.get("EXTERNAL_API_ENABLED", "1") == "1"
    EXTERNAL_API_URL = "https://remotive.com/api/remote-jobs"
    EXTERNAL_API_TIMEOUT = 6

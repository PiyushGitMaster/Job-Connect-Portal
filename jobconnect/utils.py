"""Helpers: role decorators, secure uploads, CSRF, external API."""
import os
import re
import time
import uuid
from functools import wraps
from urllib.parse import urlparse

import requests
from flask import abort, current_app, request, url_for
from flask_login import current_user

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


# --------------------------------------------------------------------------- #
# Access control
# --------------------------------------------------------------------------- #
def role_required(*roles):
    """Allow only logged-in users with one of the given roles (403 otherwise)."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return current_app.login_manager.unauthorized()
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


def safe_next(default):
    """Return a same-site redirect target taken from ?next= / form field, else default."""
    target = request.values.get("next") or ""
    parsed = urlparse(target)
    if target.startswith("/") and not target.startswith("//") and not parsed.netloc:
        return target
    return default


# --------------------------------------------------------------------------- #
# Secure file uploads
# --------------------------------------------------------------------------- #
def _signature_ok(head, ext):
    if ext == "pdf":
        return head.startswith(b"%PDF")
    if ext == "png":
        return head.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in ("jpg", "jpeg"):
        return head.startswith(b"\xff\xd8\xff")
    if ext == "webp":
        return head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    return False


def save_upload(file, folder, kind):
    """Validate and store an uploaded file. kind is 'pdf' or 'image'.

    Returns the stored (random) filename, or None when no file was submitted.
    Raises ValueError with a user-friendly message when validation fails.
    """
    if not file or not file.filename:
        return None
    name = file.filename
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    allowed = {"pdf"} if kind == "pdf" else IMAGE_EXTENSIONS
    if ext not in allowed:
        raise ValueError(
            "Resume must be a PDF file." if kind == "pdf"
            else "Image must be PNG, JPG or WEBP."
        )
    head = file.stream.read(16)
    file.stream.seek(0)
    if not _signature_ok(head, ext):
        raise ValueError("The uploaded file is corrupted or does not match its file type.")
    stored = f"{uuid.uuid4().hex}.{ext}"
    dest_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], folder)
    os.makedirs(dest_dir, exist_ok=True)
    file.save(os.path.join(dest_dir, stored))
    return stored


def delete_upload(folder, filename):
    """Best-effort removal of a stored upload."""
    if not filename:
        return
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], folder, os.path.basename(filename))
    try:
        os.remove(path)
    except OSError:
        pass


# --------------------------------------------------------------------------- #
# Validation helpers
# --------------------------------------------------------------------------- #
def valid_email(value):
    return bool(value and EMAIL_RE.match(value))


def password_problem(password):
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    return None


def to_int(value):
    """Parse an optional integer form value. Returns None for blank, raises ValueError otherwise."""
    value = (value or "").strip().replace(",", "")
    if value == "":
        return None
    n = int(value)
    if n < 0:
        raise ValueError("negative")
    return n


# --------------------------------------------------------------------------- #
# Optional external job API (Remotive). Never required for the app to work.
# --------------------------------------------------------------------------- #
_cache = {}
_CACHE_TTL = 600  # seconds


def fetch_external_jobs(search="", limit=18):
    """Return a list of dicts from the external API; [] on any failure or if disabled."""
    cfg = current_app.config
    if not cfg.get("EXTERNAL_API_ENABLED"):
        return []
    key = (search or "").lower()
    cached = _cache.get(key)
    if cached and time.time() - cached[0] < _CACHE_TTL:
        return cached[1]
    try:
        resp = requests.get(
            cfg["EXTERNAL_API_URL"],
            params={"search": search, "limit": limit} if search else {"limit": limit},
            timeout=cfg["EXTERNAL_API_TIMEOUT"],
        )
        resp.raise_for_status()
        jobs = []
        for j in resp.json().get("jobs", [])[:limit]:
            jobs.append({
                "title": j.get("title", "Untitled"),
                "company": j.get("company_name", ""),
                "category": j.get("category", ""),
                "type": (j.get("job_type") or "").replace("_", " ").title(),
                "location": j.get("candidate_required_location") or "Anywhere",
                "salary": j.get("salary") or "",
                "url": j.get("url", "#"),
                "published": (j.get("publication_date") or "")[:10],
            })
        _cache[key] = (time.time(), jobs)
        return jobs
    except Exception:  # network down, bad JSON, rate limit...
        return []

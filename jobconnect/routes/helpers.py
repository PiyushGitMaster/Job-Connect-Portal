"""Small helpers shared by the route modules."""
from flask import url_for
from flask_login import current_user


def saved_ids():
    """IDs of jobs bookmarked by the logged-in seeker (empty set otherwise)."""
    if current_user.is_authenticated and current_user.is_seeker and current_user.seeker_profile:
        return {s.job_id for s in current_user.seeker_profile.saved_jobs}
    return set()


def dashboard_url(user):
    return url_for(f"{user.role}.dashboard")

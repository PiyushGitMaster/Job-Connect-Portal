"""Public pages: home, about, contact and protected file serving."""
import os

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request,
                   send_from_directory, url_for)
from flask_login import current_user
from sqlalchemy import func

from extensions import db
from models import (Application, Company, ContactMessage, Job, JobSeeker, User,
                    log_activity)
from routes.helpers import saved_ids
from utils import valid_email

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    active = Job.query.filter_by(is_active=True)
    featured = active.filter_by(featured=True).order_by(Job.created_at.desc()).limit(6).all()
    if len(featured) < 6:
        extra = (active.filter(~Job.id.in_([j.id for j in featured]))
                 .order_by(Job.created_at.desc()).limit(6 - len(featured)).all())
        featured += extra
    counts = dict(db.session.query(Job.category, func.count(Job.id))
                  .filter(Job.is_active.is_(True)).group_by(Job.category).all())
    companies = sorted(Company.query.all(), key=lambda c: c.active_jobs_count, reverse=True)[:6]
    stats = {
        "jobs": active.count(),
        "companies": Company.query.count(),
        "seekers": User.query.filter_by(role="seeker").count(),
        "applications": Application.query.count(),
    }
    return render_template("index.html", featured=featured, counts=counts, companies=companies,
                           stats=stats, saved_ids=saved_ids())


@bp.route("/about")
def about():
    return render_template("about.html", jobs=Job.query.count(), companies=Company.query.count(),
                           seekers=JobSeeker.query.count())


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        f = request.form
        name, email = f.get("name", "").strip(), f.get("email", "").strip()
        subject, message = f.get("subject", "").strip(), f.get("message", "").strip()
        if not (name and subject and message):
            flash("Please fill in all the fields.", "danger")
        elif not valid_email(email):
            flash("Please enter a valid email address.", "danger")
        elif len(message) < 10:
            flash("Your message is too short.", "danger")
        else:
            db.session.add(ContactMessage(name=name[:100], email=email[:150],
                                          subject=subject[:150], message=message))
            log_activity(f"New contact message from {name}: '{subject[:60]}'", "fa-envelope")
            db.session.commit()
            flash("Thank you! Your message has been sent. We'll get back to you soon.", "success")
            return redirect(url_for("main.contact"))
        return render_template("contact.html", form=f)
    return render_template("contact.html", form={})


@bp.route("/uploads/<folder>/<path:filename>")
def uploaded_file(folder, filename):
    """Serve uploads. Avatars/logos are public; resumes only to the people allowed to see them."""
    if folder not in ("avatars", "logos", "resumes"):
        abort(404)
    if folder == "resumes":
        if not current_user.is_authenticated:
            abort(403)
        allowed = current_user.is_admin
        if current_user.is_seeker and current_user.seeker_profile:
            sp = current_user.seeker_profile
            allowed = sp.resume_filename == filename or bool(
                Application.query.filter_by(seeker_id=sp.id, resume_filename=filename).first())
        elif current_user.is_employer and current_user.employer_profile and \
                current_user.employer_profile.company:
            cid = current_user.employer_profile.company.id
            allowed = bool(Application.query.join(Job).filter(
                Job.company_id == cid, Application.resume_filename == filename).first())
        if not allowed:
            abort(403)
    directory = os.path.join(current_app.config["UPLOAD_FOLDER"], folder)
    return send_from_directory(directory, filename)

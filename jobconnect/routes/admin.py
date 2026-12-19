"""Administrator dashboard and management tools."""
from datetime import datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from extensions import db
from models import (APPLICATION_STATUSES, Activity, Application, Company, ContactMessage, Job,
                    JobSeeker, User, log_activity)
from utils import delete_upload, role_required

bp = Blueprint("admin", __name__, url_prefix="/admin")
admin_only = role_required("admin")
PER_PAGE = 12


def page_arg():
    try:
        return max(int(request.args.get("page", 1)), 1)
    except ValueError:
        return 1


@bp.route("/dashboard")
@admin_only
def dashboard():
    stats = {
        "users": User.query.count(),
        "employers": User.query.filter_by(role="employer").count(),
        "seekers": User.query.filter_by(role="seeker").count(),
        "jobs": Job.query.count(),
        "applications": Application.query.count(),
        "companies": Company.query.count(),
    }
    by_cat = (db.session.query(Job.category, func.count(Job.id)).group_by(Job.category)
              .order_by(func.count(Job.id).desc()).all())
    by_status = dict(db.session.query(Application.status, func.count(Application.id))
                     .group_by(Application.status).all())
    today = datetime.utcnow().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    since = datetime.combine(days[0], datetime.min.time())
    per_day = {d: 0 for d in days}
    for (ts,) in db.session.query(Application.applied_at).filter(Application.applied_at >= since):
        if ts.date() in per_day:
            per_day[ts.date()] += 1
    charts = {
        "categories": {"labels": [c for c, _ in by_cat], "values": [n for _, n in by_cat]},
        "status": {"labels": APPLICATION_STATUSES,
                   "values": [by_status.get(s, 0) for s in APPLICATION_STATUSES]},
        "users": {"labels": ["Job Seekers", "Employers", "Admins"],
                  "values": [stats["seekers"], stats["employers"],
                             stats["users"] - stats["seekers"] - stats["employers"]]},
        "daily": {"labels": [d.strftime("%d %b") for d in days], "values": list(per_day.values())},
    }
    activities = Activity.query.order_by(Activity.created_at.desc()).limit(10).all()
    return render_template("admin_dashboard.html", stats=stats, charts=charts,
                           activities=activities)


# ----------------------------------------------------------------- users --
@bp.route("/users")
@admin_only
def users():
    q, role = request.args.get("q", "").strip(), request.args.get("role", "")
    query = User.query
    if q:
        query = query.filter(db.or_(User.name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%")))
    if role in ("seeker", "employer", "admin"):
        query = query.filter_by(role=role)
    p = query.order_by(User.created_at.desc()).paginate(page=page_arg(), per_page=PER_PAGE,
                                                        error_out=False)
    args = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("admin_users.html", pagination=p, q=q, role=role, args=args)


@bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_only
def toggle_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id or user.is_admin:
        flash("You cannot suspend an administrator account.", "danger")
    else:
        user.active = not user.active
        log_activity(f"{user.name} was {'activated' if user.active else 'suspended'} by admin",
                     "fa-user-lock", current_user)
        db.session.commit()
        flash(f"{user.name} has been {'activated' if user.active else 'suspended'}.", "success")
    return redirect(request.referrer or url_for("admin.users"))


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_only
def delete_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id or user.is_admin:
        flash("Administrator accounts cannot be deleted.", "danger")
        return redirect(url_for("admin.users"))
    name = user.name
    Activity.query.filter_by(user_id=user.id).update({"user_id": None})
    db.session.delete(user)
    log_activity(f"User '{name}' was deleted by admin", "fa-user-xmark", current_user)
    db.session.commit()
    flash(f"User '{name}' and all related data were deleted.", "info")
    return redirect(url_for("admin.users"))


# ------------------------------------------------------------------ jobs --
@bp.route("/jobs")
@admin_only
def jobs():
    q = request.args.get("q", "").strip()
    query = Job.query.join(Company)
    if q:
        query = query.filter(db.or_(Job.title.ilike(f"%{q}%"), Company.name.ilike(f"%{q}%")))
    p = query.order_by(Job.created_at.desc()).paginate(page=page_arg(), per_page=PER_PAGE,
                                                       error_out=False)
    args = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("admin_jobs.html", pagination=p, q=q, args=args)


@bp.route("/jobs/<int:job_id>/delete", methods=["POST"])
@admin_only
def delete_job(job_id):
    job = db.get_or_404(Job, job_id)
    title = job.title
    db.session.delete(job)
    log_activity(f"Admin removed job listing '{title}'", "fa-trash", current_user)
    db.session.commit()
    flash(f"Job '{title}' deleted.", "info")
    return redirect(request.referrer or url_for("admin.jobs"))


@bp.route("/jobs/<int:job_id>/feature", methods=["POST"])
@admin_only
def feature_job(job_id):
    job = db.get_or_404(Job, job_id)
    job.featured = not job.featured
    db.session.commit()
    flash(f"'{job.title}' {'is now featured' if job.featured else 'removed from featured'}.",
          "success")
    return redirect(request.referrer or url_for("admin.jobs"))


@bp.route("/jobs/<int:job_id>/toggle", methods=["POST"])
@admin_only
def toggle_job(job_id):
    job = db.get_or_404(Job, job_id)
    job.is_active = not job.is_active
    db.session.commit()
    flash(f"'{job.title}' is now {'visible' if job.is_active else 'hidden'}.", "success")
    return redirect(request.referrer or url_for("admin.jobs"))


# ------------------------------------------------------------- companies --
@bp.route("/companies")
@admin_only
def companies():
    items = sorted(Company.query.all(), key=lambda c: c.name.lower())
    return render_template("admin_companies.html", companies=items)


@bp.route("/companies/<int:company_id>/delete", methods=["POST"])
@admin_only
def delete_company(company_id):
    company = db.get_or_404(Company, company_id)
    name = company.name
    delete_upload("logos", company.logo)
    db.session.delete(company)
    log_activity(f"Admin deleted company '{name}' and its jobs", "fa-building-circle-xmark",
                 current_user)
    db.session.commit()
    flash(f"Company '{name}' and all its job posts were deleted.", "info")
    return redirect(url_for("admin.companies"))


# -------------------------------------------------------------- messages --
@bp.route("/messages")
@admin_only
def messages():
    items = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return render_template("admin_messages.html", messages=items)


@bp.route("/messages/<int:msg_id>/delete", methods=["POST"])
@admin_only
def delete_message(msg_id):
    db.session.delete(db.get_or_404(ContactMessage, msg_id))
    db.session.commit()
    flash("Message deleted.", "info")
    return redirect(url_for("admin.messages"))

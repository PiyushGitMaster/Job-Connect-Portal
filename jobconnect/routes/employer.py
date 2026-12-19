"""Employer dashboard: company profile, job management and applicants."""
from datetime import date, datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from models import (APPLICATION_STATUSES, CATEGORIES, JOB_TYPES, Application, Company, Employer,
                    Job, log_activity)
from utils import delete_upload, role_required, safe_next, save_upload, to_int

bp = Blueprint("employer", __name__, url_prefix="/employer")
employer_only = role_required("employer")


def my_company():
    emp = current_user.employer_profile
    if not emp:
        emp = Employer(user_id=current_user.id)
        db.session.add(emp)
        db.session.flush()
    if not emp.company:
        db.session.add(Company(employer_id=emp.id, name=f"{current_user.name}'s Company"))
        db.session.commit()
    return emp.company


def own_job(job_id):
    job = db.get_or_404(Job, job_id)
    if job.company_id != my_company().id:
        abort(403)
    return job


@bp.route("/dashboard")
@employer_only
def dashboard():
    c = my_company()
    base = Application.query.join(Job).filter(Job.company_id == c.id)
    stats = {
        "jobs": sum(j.is_active for j in c.jobs),
        "total": base.count(),
        "pending": base.filter(Application.status == "Pending").count(),
        "shortlisted": base.filter(Application.status == "Shortlisted").count(),
    }
    recent = base.order_by(Application.applied_at.desc()).limit(6).all()
    top_jobs = sorted(c.jobs, key=lambda j: j.applications_count, reverse=True)[:5]
    return render_template("employer_dashboard.html", company=c, stats=stats, recent=recent,
                           top_jobs=top_jobs)


@bp.route("/company", methods=["GET", "POST"])
@employer_only
def company():
    c = my_company()
    emp = current_user.employer_profile
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        website = f.get("website", "").strip()
        if len(name) < 2:
            flash("Company name is required.", "danger")
            return render_template("company_form.html", company=c, emp=emp, form=f)
        if website and not website.lower().startswith(("http://", "https://")):
            flash("Website must start with http:// or https://", "danger")
            return render_template("company_form.html", company=c, emp=emp, form=f)
        try:
            logo = save_upload(request.files.get("logo"), "logos", "image")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("company_form.html", company=c, emp=emp, form=f)
        c.name = name[:150]
        c.description = f.get("description", "").strip()
        c.industry = f.get("industry", "").strip()[:100]
        c.website = website[:200]
        c.location = f.get("location", "").strip()[:120]
        c.size = f.get("size", "").strip()[:50]
        emp.phone = f.get("phone", "").strip()[:30]
        emp.designation = f.get("designation", "").strip()[:100]
        if logo:
            delete_upload("logos", c.logo)
            c.logo = logo
        db.session.commit()
        flash("Company profile saved.", "success")
        return redirect(url_for("employer.company"))
    return render_template("company_form.html", company=c, emp=emp, form={})


# ------------------------------------------------------------------ jobs --
def parse_job_form(f):
    """Return (data, error)."""
    data = {
        "title": f.get("title", "").strip(),
        "description": f.get("description", "").strip(),
        "requirements": f.get("requirements", "").strip(),
        "location": f.get("location", "").strip(),
        "category": f.get("category", ""),
        "job_type": f.get("job_type", ""),
        "featured": False,
    }
    if len(data["title"]) < 3:
        return data, "Job title must be at least 3 characters."
    if len(data["description"]) < 30:
        return data, "Please provide a job description of at least 30 characters."
    if not data["location"]:
        return data, "Location is required."
    if data["category"] not in CATEGORIES:
        return data, "Please choose a valid category."
    if data["job_type"] not in JOB_TYPES:
        return data, "Please choose a valid job type."
    try:
        data["salary_min"], data["salary_max"] = to_int(f.get("salary_min")), to_int(f.get("salary_max"))
    except ValueError:
        return data, "Salary must be a positive number."
    if data["salary_min"] and data["salary_max"] and data["salary_min"] > data["salary_max"]:
        return data, "Minimum salary cannot be greater than maximum salary."
    deadline = f.get("deadline", "").strip()
    data["deadline"] = None
    if deadline:
        try:
            data["deadline"] = datetime.strptime(deadline, "%Y-%m-%d").date()
        except ValueError:
            return data, "Invalid deadline date."
    data["title"], data["location"] = data["title"][:150], data["location"][:120]
    return data, None


@bp.route("/jobs")
@employer_only
def jobs():
    c = my_company()
    items = sorted(c.jobs, key=lambda j: j.created_at, reverse=True)
    return render_template("employer_jobs.html", jobs=items, today=date.today())


@bp.route("/jobs/new", methods=["GET", "POST"])
@employer_only
def post_job():
    c = my_company()
    if request.method == "POST":
        data, error = parse_job_form(request.form)
        if error:
            flash(error, "danger")
            return render_template("job_form.html", job=None, form=request.form)
        job = Job(company_id=c.id, **data)
        db.session.add(job)
        log_activity(f"{c.name} posted a new job: '{job.title}'", "fa-briefcase", current_user)
        db.session.commit()
        flash("Job posted successfully.", "success")
        return redirect(url_for("employer.jobs"))
    return render_template("job_form.html", job=None, form={})


@bp.route("/jobs/<int:job_id>/edit", methods=["GET", "POST"])
@employer_only
def edit_job(job_id):
    job = own_job(job_id)
    if request.method == "POST":
        data, error = parse_job_form(request.form)
        if error:
            flash(error, "danger")
            return render_template("job_form.html", job=job, form=request.form)
        data.pop("featured")        # featuring is an admin decision
        for k, v in data.items():
            setattr(job, k, v)
        job.is_active = bool(request.form.get("is_active"))
        db.session.commit()
        flash("Job updated successfully.", "success")
        return redirect(url_for("employer.jobs"))
    return render_template("job_form.html", job=job, form={})


@bp.route("/jobs/<int:job_id>/toggle", methods=["POST"])
@employer_only
def toggle_job(job_id):
    job = own_job(job_id)
    job.is_active = not job.is_active
    db.session.commit()
    flash(f"'{job.title}' is now {'active' if job.is_active else 'closed'}.", "success")
    return redirect(url_for("employer.jobs"))


@bp.route("/jobs/<int:job_id>/delete", methods=["POST"])
@employer_only
def delete_job(job_id):
    job = own_job(job_id)
    title = job.title
    db.session.delete(job)
    log_activity(f"Job '{title}' was deleted by its employer", "fa-trash", current_user)
    db.session.commit()
    flash(f"'{title}' and its applications were deleted.", "info")
    return redirect(url_for("employer.jobs"))


# ---------------------------------------------------------- applications --
@bp.route("/applications")
@employer_only
def applications():
    c = my_company()
    status = request.args.get("status", "")
    job = None
    q = Application.query.join(Job).filter(Job.company_id == c.id)
    if request.args.get("job", type=int):
        job = own_job(request.args.get("job", type=int))
        q = q.filter(Application.job_id == job.id)
    if status in APPLICATION_STATUSES:
        q = q.filter(Application.status == status)
    apps = q.order_by(Application.applied_at.desc()).all()
    return render_template("employer_applications.html", apps=apps, job=job, status=status,
                           my_jobs=sorted(c.jobs, key=lambda j: j.title))


@bp.route("/applications/<int:app_id>/status", methods=["POST"])
@employer_only
def update_status(app_id):
    app_ = db.get_or_404(Application, app_id)
    if app_.job.company_id != my_company().id:
        abort(403)
    new = request.form.get("status", "")
    if new not in APPLICATION_STATUSES:
        flash("Invalid status.", "danger")
    else:
        app_.status = new
        log_activity(f"{app_.seeker.user.name}'s application for '{app_.job.title}' marked {new}",
                     "fa-clipboard-check", current_user)
        db.session.commit()
        flash(f"{app_.seeker.user.name} marked as {new}.", "success")
    return redirect(safe_next(url_for("employer.applications")))

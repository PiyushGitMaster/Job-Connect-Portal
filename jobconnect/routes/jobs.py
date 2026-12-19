"""Public job browsing, job details, applying and bookmarking."""
from datetime import date

from flask import (Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for)
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Application, Company, Job, SavedJob, log_activity
from routes.helpers import saved_ids
from utils import fetch_external_jobs, role_required, save_upload, to_int

bp = Blueprint("jobs", __name__)


@bp.route("/jobs")
def browse():
    a = request.args
    q = a.get("q", "").strip()
    location = a.get("location", "").strip()
    category = a.get("category", "")
    job_type = a.get("job_type", "")
    sort = a.get("sort", "newest")
    try:
        min_salary, max_salary = to_int(a.get("min_salary")), to_int(a.get("max_salary"))
    except ValueError:
        min_salary = max_salary = None
        flash("Salary values must be positive numbers.", "warning")

    query = Job.query.join(Company).filter(Job.is_active.is_(True))
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Job.title.ilike(like), Company.name.ilike(like),
                                    Job.description.ilike(like), Job.requirements.ilike(like)))
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    if category:
        query = query.filter(Job.category == category)
    if job_type:
        query = query.filter(Job.job_type == job_type)
    if min_salary is not None:
        query = query.filter(db.func.coalesce(Job.salary_max, Job.salary_min, 0) >= min_salary)
    if max_salary is not None:
        query = query.filter(db.func.coalesce(Job.salary_min, Job.salary_max, 0) <= max_salary)
    query = query.order_by(Job.created_at.asc() if sort == "oldest" else Job.created_at.desc())

    try:
        page = max(int(a.get("page", 1)), 1)
    except ValueError:
        page = 1
    from flask import current_app
    pagination = query.paginate(page=page, per_page=current_app.config["JOBS_PER_PAGE"],
                                error_out=False)
    args = {k: v for k, v in a.items() if k != "page" and v}
    return render_template("jobs.html", pagination=pagination, args=args, saved_ids=saved_ids(),
                           f={"q": q, "location": location, "category": category,
                              "job_type": job_type, "sort": sort,
                              "min_salary": a.get("min_salary", ""),
                              "max_salary": a.get("max_salary", "")})


@bp.route("/jobs/external")
def external():
    """JSON feed of optional external jobs, loaded asynchronously by the jobs page."""
    return jsonify(fetch_external_jobs(request.args.get("q", "").strip(), limit=12))


@bp.route("/jobs/<int:job_id>")
def details(job_id):
    job = db.get_or_404(Job, job_id)
    owner = (current_user.is_authenticated and current_user.is_employer
             and current_user.employer_profile and current_user.employer_profile.company
             and current_user.employer_profile.company.id == job.company_id)
    if not job.is_active and not (owner or (current_user.is_authenticated and current_user.is_admin)):
        abort(404)
    application = None
    if current_user.is_authenticated and current_user.is_seeker and current_user.seeker_profile:
        application = Application.query.filter_by(
            job_id=job.id, seeker_id=current_user.seeker_profile.id).first()
    similar = (Job.query.filter(Job.id != job.id, Job.is_active.is_(True),
                                Job.category == job.category)
               .order_by(Job.created_at.desc()).limit(3).all())
    expired = bool(job.deadline and job.deadline < date.today())
    return render_template("job_details.html", job=job, application=application, similar=similar,
                           saved_ids=saved_ids(), expired=expired, owner=owner)


@bp.route("/jobs/<int:job_id>/apply", methods=["POST"])
@role_required("seeker")
def apply(job_id):
    job = db.get_or_404(Job, job_id)
    seeker = current_user.seeker_profile
    back = redirect(url_for("jobs.details", job_id=job.id))
    if not job.is_active or (job.deadline and job.deadline < date.today()):
        flash("This job is no longer accepting applications.", "warning")
        return back
    if Application.query.filter_by(job_id=job.id, seeker_id=seeker.id).first():
        flash("You have already applied for this job.", "warning")
        return back
    cover = request.form.get("cover_letter", "").strip()
    if len(cover) < 30:
        flash("Please write a cover letter of at least 30 characters.", "danger")
        return back
    try:
        resume = save_upload(request.files.get("resume"), "resumes", "pdf")
    except ValueError as exc:
        flash(str(exc), "danger")
        return back
    resume = resume or seeker.resume_filename
    if not resume:
        flash("Please upload your resume (PDF) or add one to your profile.", "danger")
        return back
    try:
        db.session.add(Application(job_id=job.id, seeker_id=seeker.id, cover_letter=cover,
                                   resume_filename=resume))
        log_activity(f"{current_user.name} applied for '{job.title}' at {job.company.name}",
                     "fa-paper-plane", current_user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("You have already applied for this job.", "warning")
        return back
    flash("Application submitted successfully. Good luck!", "success")
    return redirect(url_for("seeker.applications"))


@bp.route("/jobs/<int:job_id>/save", methods=["POST"])
@role_required("seeker")
def toggle_save(job_id):
    job = db.get_or_404(Job, job_id)
    seeker = current_user.seeker_profile
    existing = SavedJob.query.filter_by(job_id=job.id, seeker_id=seeker.id).first()
    if existing:
        db.session.delete(existing)
        saved, msg = False, "Removed from saved jobs."
    else:
        db.session.add(SavedJob(job_id=job.id, seeker_id=seeker.id))
        saved, msg = True, "Job saved to your bookmarks."
    db.session.commit()
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(saved=saved, message=msg)
    flash(msg, "success" if saved else "info")
    return redirect(request.referrer or url_for("jobs.details", job_id=job.id))


@bp.route("/company/<int:company_id>")
def company(company_id):
    company = db.get_or_404(Company, company_id)
    jobs = [j for j in sorted(company.jobs, key=lambda j: j.created_at, reverse=True) if j.is_active]
    return render_template("company_detail.html", company=company, jobs=jobs, saved_ids=saved_ids())

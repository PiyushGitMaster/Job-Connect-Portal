"""Job seeker dashboard, profile, applications and saved jobs."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from models import APPLICATION_STATUSES, Application, Job, JobSeeker, log_activity
from utils import delete_upload, role_required, save_upload, to_int

bp = Blueprint("seeker", __name__, url_prefix="/seeker")
seeker_only = role_required("seeker")


def profile_of_user():
    if not current_user.seeker_profile:
        db.session.add(JobSeeker(user_id=current_user.id))
        db.session.commit()
    return current_user.seeker_profile


@bp.route("/dashboard")
@seeker_only
def dashboard():
    p = profile_of_user()
    apps = sorted(p.applications, key=lambda a: a.applied_at, reverse=True)
    stats = {
        "applied": len(apps),
        "shortlisted": sum(a.status == "Shortlisted" for a in apps),
        "accepted": sum(a.status == "Accepted" for a in apps),
        "saved": len(p.saved_jobs),
    }
    applied_ids = [a.job_id for a in apps]
    rec = Job.query.filter(Job.is_active.is_(True), ~Job.id.in_(applied_ids or [0]))
    skills = p.skill_list
    if skills:
        matched = rec.filter(db.or_(*[Job.title.ilike(f"%{s}%") for s in skills] +
                                    [Job.description.ilike(f"%{s}%") for s in skills]))
        recommended = matched.order_by(Job.created_at.desc()).limit(4).all()
    else:
        recommended = []
    if len(recommended) < 4:
        ids = [j.id for j in recommended] or [0]
        recommended += (rec.filter(~Job.id.in_(ids)).order_by(Job.created_at.desc())
                        .limit(4 - len(recommended)).all())
    saved = {s.job_id for s in p.saved_jobs}
    return render_template("seeker_dashboard.html", p=p, stats=stats, recent=apps[:5],
                           recommended=recommended, saved_ids=saved)


@bp.route("/profile", methods=["GET", "POST"])
@seeker_only
def profile():
    p = profile_of_user()
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        try:
            years = to_int(f.get("experience_years"))
        except ValueError:
            flash("Experience must be a positive whole number.", "danger")
            return render_template("seeker_profile.html", p=p, form=f)
        if len(name) < 2:
            flash("Name is required.", "danger")
            return render_template("seeker_profile.html", p=p, form=f)
        try:
            pic = save_upload(request.files.get("profile_picture"), "avatars", "image")
            resume = save_upload(request.files.get("resume"), "resumes", "pdf")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("seeker_profile.html", p=p, form=f)
        current_user.name = name[:100]
        p.phone = f.get("phone", "").strip()[:30]
        p.location = f.get("location", "").strip()[:120]
        p.headline = f.get("headline", "").strip()[:150]
        p.bio = f.get("bio", "").strip()
        p.skills = ", ".join(s.strip() for s in f.get("skills", "").split(",") if s.strip())[:300]
        p.education = f.get("education", "").strip()[:200]
        p.experience_years = years or 0
        if pic:
            delete_upload("avatars", p.profile_picture)
            p.profile_picture = pic
        if resume:
            p.resume_filename = resume   # old file kept: applications may reference it
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("seeker.profile"))
    return render_template("seeker_profile.html", p=p, form={})


@bp.route("/applications")
@seeker_only
def applications():
    p = profile_of_user()
    status = request.args.get("status", "")
    q = Application.query.filter_by(seeker_id=p.id)
    if status in APPLICATION_STATUSES:
        q = q.filter_by(status=status)
    apps = q.order_by(Application.applied_at.desc()).all()
    counts = {s: Application.query.filter_by(seeker_id=p.id, status=s).count()
              for s in APPLICATION_STATUSES}
    return render_template("seeker_applications.html", apps=apps, status=status, counts=counts,
                           total=sum(counts.values()))


@bp.route("/applications/<int:app_id>/withdraw", methods=["POST"])
@seeker_only
def withdraw(app_id):
    app_ = db.get_or_404(Application, app_id)
    if app_.seeker_id != profile_of_user().id:
        return redirect(url_for("seeker.applications"))
    title = app_.job.title
    db.session.delete(app_)
    log_activity(f"{current_user.name} withdrew application for '{title}'", "fa-rotate-left",
                 current_user)
    db.session.commit()
    flash(f"Your application for '{title}' has been withdrawn.", "info")
    return redirect(url_for("seeker.applications"))


@bp.route("/saved")
@seeker_only
def saved():
    p = profile_of_user()
    jobs = [s.job for s in sorted(p.saved_jobs, key=lambda s: s.saved_at, reverse=True)]
    return render_template("seeker_saved.html", jobs=jobs, saved_ids={j.id for j in jobs})

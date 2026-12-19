"""Registration, login and logout."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models import Company, Employer, JobSeeker, User, log_activity
from routes.helpers import dashboard_url
from utils import password_problem, safe_next, valid_email

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(dashboard_url(current_user))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first() if email else None
        if not valid_email(email) or not password:
            flash("Please enter a valid email and password.", "danger")
        elif not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
        elif not user.active:
            flash("Your account has been suspended. Please contact support.", "danger")
        else:
            login_user(user, remember=bool(request.form.get("remember")))
            flash(f"Welcome back, {user.name.split()[0]}!", "success")
            return redirect(safe_next(dashboard_url(user)))
    return render_template("login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(dashboard_url(current_user))
    preset = request.args.get("role", "seeker")
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        email = f.get("email", "").strip().lower()
        password = f.get("password", "")
        role = f.get("role", "seeker")
        company = f.get("company_name", "").strip()
        error = None
        if len(name) < 2 or len(name) > 100:
            error = "Please enter your full name (2-100 characters)."
        elif not valid_email(email):
            error = "Please enter a valid email address."
        elif role not in ("seeker", "employer"):
            error = "Please choose a valid account type."
        elif password_problem(password):
            error = password_problem(password)
        elif password != f.get("confirm_password", ""):
            error = "Passwords do not match."
        elif role == "employer" and len(company) < 2:
            error = "Please enter your company name."
        elif User.query.filter_by(email=email).first():
            error = "An account with this email already exists."
        if error:
            flash(error, "danger")
            return render_template("register.html", form=f, preset=role)

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        if role == "seeker":
            db.session.add(JobSeeker(user_id=user.id))
        else:
            emp = Employer(user_id=user.id)
            db.session.add(emp)
            db.session.flush()
            db.session.add(Company(employer_id=emp.id, name=company[:150]))
        log_activity(f"{name} registered as {role}", "fa-user-plus", user)
        db.session.commit()
        login_user(user)
        flash("Account created successfully. Welcome to JobConnect!", "success")
        return redirect(dashboard_url(user))
    return render_template("register.html", form={}, preset=preset)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))

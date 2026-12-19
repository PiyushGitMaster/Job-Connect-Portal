"""JobConnect - Connecting Talent with Opportunities.

Run with:  python app.py   (or)   flask --app app run --debug
"""
import hmac
import os
import secrets
from datetime import datetime

import click
from flask import Flask, abort, render_template, request, session

from config import Config
from extensions import db, login_manager
from models import (APPLICATION_STATUSES, CATEGORIES, CATEGORY_ICONS, JOB_TYPES, User)


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # ---- blueprints -------------------------------------------------------
    from routes.admin import bp as admin_bp
    from routes.auth import bp as auth_bp
    from routes.employer import bp as employer_bp
    from routes.jobs import bp as jobs_bp
    from routes.main import bp as main_bp
    from routes.seeker import bp as seeker_bp

    for bp in (main_bp, auth_bp, jobs_bp, seeker_bp, employer_bp, admin_bp):
        app.register_blueprint(bp)

    # ---- CSRF protection (token stored in session, checked on every POST) ----
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    @app.before_request
    def csrf_protect():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            expected = session.get("_csrf", "")
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken", "")
            if not expected or not sent or not hmac.compare_digest(expected, sent):
                abort(400)

    app.jinja_env.globals["csrf_token"] = csrf_token

    # ---- template helpers -------------------------------------------------
    @app.context_processor
    def inject_globals():
        return {
            "CATEGORIES": CATEGORIES,
            "CATEGORY_ICONS": CATEGORY_ICONS,
            "JOB_TYPES": JOB_TYPES,
            "STATUSES": APPLICATION_STATUSES,
            "CURRENCY": app.config["CURRENCY"],
            "current_year": datetime.utcnow().year,
        }

    @app.template_filter("timeago")
    def timeago(dt):
        if not dt:
            return ""
        seconds = int((datetime.utcnow() - dt).total_seconds())
        if seconds < 60:
            return "just now"
        for unit, size in (("year", 31536000), ("month", 2592000), ("week", 604800),
                           ("day", 86400), ("hour", 3600), ("minute", 60)):
            if seconds >= size:
                n = seconds // size
                return f"{n} {unit}{'s' if n != 1 else ''} ago"
        return "just now"

    @app.template_filter("salary")
    def salary(job):
        cur = app.config["CURRENCY"]
        lo, hi = job.salary_min, job.salary_max
        if lo and hi:
            return f"{cur}{lo:,} - {cur}{hi:,} / year"
        if hi:
            return f"Up to {cur}{hi:,} / year"
        if lo:
            return f"From {cur}{lo:,} / year"
        return "Salary not disclosed"

    @app.template_filter("dt")
    def fmt_dt(value, fmt="%d %b %Y"):
        return value.strftime(fmt) if value else ""

    # ---- error pages ------------------------------------------------------
    messages = {
        400: ("Bad request", "Your session may have expired. Please go back, refresh the page and try again."),
        403: ("Access denied", "You do not have permission to view this page."),
        404: ("Page not found", "The page you are looking for does not exist or has been moved."),
        413: ("File too large", "The uploaded file exceeds the 5 MB limit."),
        500: ("Something went wrong", "An unexpected error occurred. Please try again later."),
    }

    def make_handler(code):
        def handler(_err):
            title, text = messages[code]
            return render_template("error.html", code=code, title=title, text=text), code
        return handler

    for code in messages:
        app.register_error_handler(code, make_handler(code))

    # ---- CLI commands -----------------------------------------------------
    @app.cli.command("init-db")
    def init_db_command():
        """Create all database tables."""
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("seed")
    def seed_command():
        """Load demo data (only if the database has no users)."""
        from seed import seed_demo
        db.create_all()
        if User.query.count():
            click.echo("Database already has users - skipping demo data.")
            return
        seed_demo()
        click.echo("Demo data loaded. Admin: admin@jobconnect.com / Admin@123")

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt="Email")
    @click.password_option()
    def create_admin_command(name, email, password):
        """Create an administrator account."""
        from seed import create_admin
        db.create_all()
        if User.query.filter_by(email=email.lower()).first():
            raise click.ClickException("A user with that email already exists.")
        create_admin(name, email, password)
        click.echo(f"Admin account created for {email}.")

    # ---- database bootstrap -----------------------------------------------
    with app.app_context():
        db.create_all()
        if app.config["AUTO_SEED"] and User.query.count() == 0:
            from seed import seed_demo
            seed_demo()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)

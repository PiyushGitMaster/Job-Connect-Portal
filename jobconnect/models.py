"""Database models for JobConnect."""
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db

CATEGORIES = [
    "Information Technology",
    "Software Development",
    "Design & Creative",
    "Marketing & Sales",
    "Finance & Accounting",
    "Healthcare",
    "Education",
    "Engineering",
    "Human Resources",
    "Customer Support",
]

CATEGORY_ICONS = {
    "Information Technology": "fa-server",
    "Software Development": "fa-code",
    "Design & Creative": "fa-palette",
    "Marketing & Sales": "fa-bullhorn",
    "Finance & Accounting": "fa-chart-line",
    "Healthcare": "fa-heart-pulse",
    "Education": "fa-graduation-cap",
    "Engineering": "fa-gears",
    "Human Resources": "fa-users",
    "Customer Support": "fa-headset",
}

JOB_TYPES = ["Full-time", "Part-time", "Internship", "Remote"]
APPLICATION_STATUSES = ["Pending", "Shortlisted", "Rejected", "Accepted"]
ROLES = ("seeker", "employer", "admin")


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="seeker", index=True)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    seeker_profile = db.relationship(
        "JobSeeker", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    employer_profile = db.relationship(
        "Employer", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    # Flask-Login uses this to refuse suspended accounts
    @property
    def is_active(self):
        return self.active

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_seeker(self):
        return self.role == "seeker"

    @property
    def is_employer(self):
        return self.role == "employer"

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def initials(self):
        parts = [p for p in self.name.split() if p]
        return "".join(p[0] for p in parts[:2]).upper() or "U"

    @property
    def avatar(self):
        if self.seeker_profile and self.seeker_profile.profile_picture:
            return self.seeker_profile.profile_picture
        return None

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class JobSeeker(db.Model):
    __tablename__ = "job_seekers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    phone = db.Column(db.String(30))
    location = db.Column(db.String(120))
    headline = db.Column(db.String(150))
    bio = db.Column(db.Text)
    skills = db.Column(db.String(300))
    experience_years = db.Column(db.Integer, default=0)
    education = db.Column(db.String(200))
    profile_picture = db.Column(db.String(200))
    resume_filename = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship("User", back_populates="seeker_profile")
    applications = db.relationship(
        "Application", back_populates="seeker", cascade="all, delete-orphan"
    )
    saved_jobs = db.relationship(
        "SavedJob", back_populates="seeker", cascade="all, delete-orphan"
    )

    @property
    def skill_list(self):
        return [s.strip() for s in (self.skills or "").split(",") if s.strip()]

    @property
    def completeness(self):
        fields = [
            self.user.name, self.phone, self.location, self.headline, self.bio,
            self.skills, self.education, self.profile_picture, self.resume_filename,
        ]
        return int(100 * sum(1 for f in fields if f) / len(fields))


class Employer(db.Model):
    __tablename__ = "employers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    phone = db.Column(db.String(30))
    designation = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="employer_profile")
    company = db.relationship(
        "Company", back_populates="employer", uselist=False, cascade="all, delete-orphan"
    )


class Company(db.Model):
    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)
    employer_id = db.Column(
        db.Integer, db.ForeignKey("employers.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    name = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.Text)
    industry = db.Column(db.String(100))
    website = db.Column(db.String(200))
    location = db.Column(db.String(120))
    size = db.Column(db.String(50))
    logo = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employer = db.relationship("Employer", back_populates="company")
    jobs = db.relationship("Job", back_populates="company", cascade="all, delete-orphan")

    @property
    def active_jobs_count(self):
        return sum(1 for j in self.jobs if j.is_active)


class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(
        db.Integer, db.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text)
    location = db.Column(db.String(120), nullable=False, index=True)
    category = db.Column(db.String(60), nullable=False, index=True)
    job_type = db.Column(db.String(30), nullable=False, index=True)
    salary_min = db.Column(db.Integer)
    salary_max = db.Column(db.Integer)
    deadline = db.Column(db.Date)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    featured = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company = db.relationship("Company", back_populates="jobs")
    applications = db.relationship(
        "Application", back_populates="job", cascade="all, delete-orphan"
    )
    saves = db.relationship("SavedJob", back_populates="job", cascade="all, delete-orphan")

    @property
    def applications_count(self):
        return len(self.applications)

    @property
    def skills_hint(self):
        return [r.strip(" -•") for r in (self.requirements or "").splitlines() if r.strip()][:4]


class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        db.UniqueConstraint("job_id", "seeker_id", name="uq_application_job_seeker"),
    )

    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(
        db.Integer, db.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seeker_id = db.Column(
        db.Integer, db.ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    cover_letter = db.Column(db.Text, nullable=False)
    resume_filename = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Pending", index=True)
    applied_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    job = db.relationship("Job", back_populates="applications")
    seeker = db.relationship("JobSeeker", back_populates="applications")


class SavedJob(db.Model):
    __tablename__ = "saved_jobs"
    __table_args__ = (db.UniqueConstraint("job_id", "seeker_id", name="uq_saved_job_seeker"),)

    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(
        db.Integer, db.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seeker_id = db.Column(
        db.Integer, db.ForeignKey("job_seekers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    saved_at = db.Column(db.DateTime, default=datetime.utcnow)

    job = db.relationship("Job", back_populates="saves")
    seeker = db.relationship("JobSeeker", back_populates="saved_jobs")


class Activity(db.Model):
    """Lightweight audit trail shown in the admin dashboard."""

    __tablename__ = "activities"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    message = db.Column(db.String(255), nullable=False)
    icon = db.Column(db.String(40), default="fa-circle-info")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    user = db.relationship("User")


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def log_activity(message, icon="fa-circle-info", user=None):
    """Add an Activity row to the current session (caller commits)."""
    db.session.add(Activity(message=message, icon=icon, user_id=user.id if user else None))

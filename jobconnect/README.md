# JobConnect - Connecting Talent with Opportunities

A complete job portal built with **Flask, SQLAlchemy (SQLite), Flask-Login and Bootstrap 5**.
Job seekers search and apply for jobs, employers post vacancies and manage applicants, and an admin oversees the whole platform.

## Features

**Job Seeker** - register/login, profile with picture and PDF resume, search and filter jobs, job details, apply with cover letter + resume (duplicate applications blocked), track status, withdraw an application, save/bookmark jobs, recommended jobs.

**Employer** - register with company, company profile + logo, post / edit / close / delete jobs, view applicants per job, open resumes and cover letters, update status (Pending, Shortlisted, Rejected, Accepted).

**Admin** - platform statistics with Chart.js charts, recent activity feed, manage users (suspend / activate / delete), manage job listings (delete, feature, hide), manage companies, read contact messages.

**General** - responsive Bootstrap UI, toast notifications, loading indicators, empty states, CSRF protection, role-based access control, secure upload validation (extension + file signature + random file names), optional external job API (Remotive), demo data loaded automatically on first run.

## Tech stack
Python 3.10+, Flask 3, Flask-SQLAlchemy 3, Flask-Login, Werkzeug password hashing, SQLite, HTML5/CSS3/JavaScript, Bootstrap 5, Font Awesome, Chart.js.

## Installation

```bash
cd jobconnect
python -m venv venv
venv\Scripts\activate          # Windows      (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000**. On the first start the database (`instance/jobconnect.db`) is created and filled with demo data automatically.

Useful commands:

```bash
flask --app app init-db        # create tables only
flask --app app seed           # load demo data (only if DB has no users)
flask --app app create-admin   # create your own admin account
```

To start fresh, stop the app and delete `instance/jobconnect.db` and `uploads/`, then run it again.
Set `AUTO_SEED=0` to disable automatic demo data, and `EXTERNAL_API_ENABLED=0` to disable the external job API.

## Demo accounts (testing all three roles)

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@jobconnect.com | Admin@123 |
| Employer | employer@jobconnect.com | Employer@123 (company: TechNova Solutions) |
| Job Seeker | seeker@jobconnect.com | Seeker@123 |

More demo users: `emily@example.com`, `rohan@example.com`, `sophia@example.com` (Seeker@123) and other employers (`daniel@pixelforge.example.com`, ... Employer@123).

**Test checklist**
1. *Seeker*: log in, browse/filter jobs, open a job, apply (cover letter + PDF), save a job, open My Applications, withdraw, edit profile.
2. *Employer*: log in, Post a Job, edit/close/delete it, open Applications, view resume, change a status, then log in as the seeker and see the new status.
3. *Admin*: log in, check charts, suspend a user (they can no longer log in), delete a job, delete a company, read messages.
4. *Security*: while logged in as a seeker open `/admin/dashboard` or `/employer/dashboard` - you get "Access denied" (403).

## Creating the admin account
Admins cannot self-register. Either use the demo admin above, or run `flask --app app create-admin` and enter name, email and password.

## Database structure

| Table | Purpose | Key columns |
|-------|---------|-------------|
| `users` | Login accounts for every role | id, name, email (unique), password_hash, role, active, created_at |
| `job_seekers` | Seeker profile (1-1 with users) | user_id (FK), phone, location, headline, bio, skills, experience_years, education, profile_picture, resume_filename |
| `employers` | Employer profile (1-1 with users) | user_id (FK), phone, designation |
| `companies` | Company of an employer (1-1) | employer_id (FK), name, description, industry, website, location, size, logo |
| `jobs` | Job listings | company_id (FK), title, description, requirements, location, category, job_type, salary_min/max, deadline, is_active, featured, created_at |
| `applications` | Job applications | job_id (FK), seeker_id (FK), cover_letter, resume_filename, status, applied_at - **unique (job_id, seeker_id)** prevents duplicates |
| `saved_jobs` | Bookmarks | job_id (FK), seeker_id (FK), saved_at - unique pair |
| `activities` | Admin activity feed | user_id (FK), message, icon, created_at |
| `contact_messages` | Contact form submissions | name, email, subject, message |

Deleting a user, company or job cascades to its dependent records.

## Project structure

```
jobconnect/
  app.py  config.py  models.py  extensions.py  utils.py  seed.py  requirements.txt
  routes/   main.py auth.py jobs.py seeker.py employer.py admin.py helpers.py
  templates/  base.html dash_base.html _macros.html index.html jobs.html job_details.html ...
  static/   css/style.css  js/main.js  images/
  uploads/  (avatars, logos, resumes - created automatically)
  instance/ (SQLite database)
```

## Security notes
Passwords hashed with Werkzeug; CSRF token on every POST form; role checks on every dashboard route; uploads limited to 5 MB, validated by extension and file signature and stored under random names; resumes are only downloadable by the owner, the employer who received the application, and admins; open-redirect protection on `?next=`. Change `SECRET_KEY` (environment variable) before any real deployment.

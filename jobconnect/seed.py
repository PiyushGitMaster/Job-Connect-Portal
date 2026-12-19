"""Demo data so the application can be tested immediately."""
import os
import random
import uuid
from datetime import datetime, timedelta

from flask import current_app

from extensions import db
from models import (Activity, Application, Company, ContactMessage, Employer, Job, JobSeeker,
                    SavedJob, User)

ADMIN = {"name": "Site Administrator", "email": "admin@jobconnect.com", "password": "Admin@123"}

EMPLOYERS = [
    ("Priya Sharma", "employer@jobconnect.com", "Employer@123", "TechNova Solutions",
     "Information Technology", "Bengaluru, India", "201-500",
     "TechNova builds cloud platforms and AI-powered products for global enterprises. "
     "We value ownership, learning and a collaborative engineering culture.", "https://technova.example.com"),
    ("Daniel Carter", "daniel@pixelforge.example.com", "Employer@123", "PixelForge Studio",
     "Design & Creative", "London, UK", "51-200",
     "An award-winning product design studio crafting delightful digital experiences "
     "for startups and Fortune 500 brands.", "https://pixelforge.example.com"),
    ("Meera Iyer", "meera@medicare.example.com", "Employer@123", "MediCare Plus",
     "Healthcare", "Mumbai, India", "501-1000",
     "MediCare Plus operates a network of hospitals and digital health services "
     "focused on accessible, patient-first care.", "https://medicareplus.example.com"),
    ("Arjun Mehta", "arjun@finwise.example.com", "Employer@123", "FinWise Capital",
     "Finance & Accounting", "New York, USA", "201-500",
     "FinWise is a fast-growing fintech delivering investment, lending and "
     "analytics tools to millions of customers.", "https://finwise.example.com"),
    ("Sara Khan", "sara@edubridge.example.com", "Employer@123", "EduBridge Learning",
     "Education", "Remote", "51-200",
     "EduBridge is an online learning platform connecting students with "
     "world-class instructors and career-ready skills.", "https://edubridge.example.com"),
    ("Tom Reynolds", "tom@buildright.example.com", "Employer@123", "BuildRight Engineering",
     "Engineering", "Chicago, USA", "1000+",
     "BuildRight delivers sustainable infrastructure and mechanical engineering "
     "projects across three continents.", "https://buildright.example.com"),
]

SEEKERS = [
    ("Aarav Patel", "seeker@jobconnect.com", "Seeker@123", "Full Stack Developer",
     "Delhi, India", "Python, Flask, JavaScript, SQL, React", 3,
     "B.Tech in Computer Science", "Passionate developer who enjoys building clean, "
     "user-friendly web products."),
    ("Emily Johnson", "emily@example.com", "Seeker@123", "UI/UX Designer",
     "London, UK", "Figma, UX Research, Prototyping, CSS", 4,
     "BA in Interaction Design", "Designer focused on accessible and data-informed experiences."),
    ("Rohan Verma", "rohan@example.com", "Seeker@123", "Digital Marketing Specialist",
     "Mumbai, India", "SEO, Content Strategy, Google Ads, Analytics", 2,
     "MBA in Marketing", "Growth-minded marketer with a track record of scaling organic traffic."),
    ("Sophia Lee", "sophia@example.com", "Seeker@123", "Data Analyst",
     "New York, USA", "Python, SQL, Tableau, Statistics", 1,
     "BSc in Statistics", "Curious analyst who turns messy data into clear decisions."),
]

# (title, company index, category, type, location, salary_min, salary_max, featured, description, requirements)
JOBS = [
    ("Senior Python Developer", 0, "Software Development", "Full-time", "Bengaluru, India", 90000, 130000, True,
     "Design and build scalable backend services using Python and Flask. You will own features end-to-end, "
     "mentor junior engineers and collaborate closely with product and design.",
     "5+ years of Python experience\nStrong knowledge of REST APIs and SQL\nExperience with cloud platforms (AWS/GCP)\nExcellent communication skills"),
    ("Frontend Engineer (React)", 0, "Software Development", "Remote", "Remote", 70000, 105000, True,
     "Create fast, accessible user interfaces for our enterprise dashboards. Work with designers to turn "
     "ideas into polished, production-ready components.",
     "3+ years with React and modern JavaScript\nSolid HTML/CSS skills\nExperience with testing\nEye for design detail"),
    ("DevOps Engineer", 0, "Information Technology", "Full-time", "Bengaluru, India", 85000, 120000, False,
     "Automate our CI/CD pipelines, manage Kubernetes clusters and improve reliability across environments.",
     "Experience with Docker and Kubernetes\nInfrastructure as Code (Terraform)\nLinux administration\nMonitoring and incident response"),
    ("Software Engineering Intern", 0, "Software Development", "Internship", "Bengaluru, India", 15000, 25000, False,
     "A six-month paid internship working alongside senior engineers on real product features.",
     "Pursuing a degree in Computer Science\nKnowledge of Python or JavaScript\nStrong willingness to learn"),
    ("Senior Product Designer", 1, "Design & Creative", "Full-time", "London, UK", 75000, 110000, True,
     "Lead end-to-end design for flagship client products, from discovery and wireframes to polished UI systems.",
     "5+ years of product design experience\nPortfolio showing UX process\nProficiency in Figma\nExperience running user research"),
    ("UI/UX Designer", 1, "Design & Creative", "Remote", "Remote", 55000, 85000, False,
     "Join our remote design team to craft intuitive interfaces and design systems for SaaS products.",
     "2+ years of UI/UX design experience\nStrong visual design skills\nFamiliarity with design systems\nGood collaboration habits"),
    ("Motion Graphics Intern", 1, "Design & Creative", "Internship", "London, UK", 12000, 20000, False,
     "Support our creative team by producing animations and motion assets for client campaigns.",
     "Basic knowledge of After Effects\nCreative portfolio\nAttention to detail"),
    ("Registered Nurse", 2, "Healthcare", "Full-time", "Mumbai, India", 35000, 55000, False,
     "Provide high-quality patient care in our multi-specialty hospital, working with doctors and care teams.",
     "Nursing degree and valid registration\n2+ years hospital experience\nCompassion and strong teamwork"),
    ("Healthcare Data Analyst", 2, "Healthcare", "Full-time", "Mumbai, India", 45000, 70000, True,
     "Analyse patient flow, operational metrics and outcomes to help leadership improve care delivery.",
     "Experience with SQL and Excel\nKnowledge of Tableau or Power BI\nAnalytical mindset"),
    ("Telemedicine Support Associate", 2, "Customer Support", "Part-time", "Mumbai, India", 20000, 30000, False,
     "Assist patients with booking, technical help and follow-up during virtual consultations.",
     "Excellent communication skills\nComfortable with computers\nPatience and empathy"),
    ("Financial Analyst", 3, "Finance & Accounting", "Full-time", "New York, USA", 80000, 115000, True,
     "Build financial models, forecast revenue and support strategic planning for our lending products.",
     "Bachelor's in Finance or Economics\nAdvanced Excel skills\n2+ years in financial analysis\nAttention to detail"),
    ("Backend Engineer - Payments", 3, "Software Development", "Full-time", "New York, USA", 110000, 160000, False,
     "Develop secure, high-throughput payment services handling millions of transactions every month.",
     "4+ years of backend development\nExperience with distributed systems\nKnowledge of payment security (PCI)\nStrong testing culture"),
    ("Accounts Executive", 3, "Finance & Accounting", "Part-time", "New York, USA", 30000, 45000, False,
     "Manage invoicing, reconciliations and month-end reporting for our growing finance team.",
     "Knowledge of accounting principles\nExperience with QuickBooks or similar\nStrong organisational skills"),
    ("Marketing Intern", 3, "Marketing & Sales", "Internship", "New York, USA", 18000, 26000, False,
     "Help plan campaigns, create social content and analyse engagement metrics.",
     "Studying marketing or communications\nCreative writing skills\nFamiliarity with social platforms"),
    ("Online Instructor - Data Science", 4, "Education", "Remote", "Remote", 40000, 70000, True,
     "Teach engaging live and recorded data science courses to learners worldwide.",
     "Master's in a quantitative field\nTeaching or mentoring experience\nStrong Python and statistics knowledge"),
    ("Curriculum Designer", 4, "Education", "Remote", "Remote", 45000, 65000, False,
     "Design learning paths, assessments and course materials aligned with industry skills.",
     "Experience in instructional design\nExcellent writing skills\nUnderstanding of adult learning"),
    ("Student Success Advisor", 4, "Customer Support", "Full-time", "Remote", 30000, 48000, False,
     "Guide learners through their journey, resolve queries and boost course completion rates.",
     "Great communication skills\nCustomer service experience\nOrganised and empathetic"),
    ("Digital Marketing Manager", 4, "Marketing & Sales", "Full-time", "Remote", 60000, 90000, False,
     "Own acquisition across SEO, paid ads and email to grow our learner base.",
     "4+ years in digital marketing\nExperience with Google Ads and Analytics\nData-driven decision making"),
    ("Civil Site Engineer", 5, "Engineering", "Full-time", "Chicago, USA", 65000, 95000, False,
     "Supervise construction sites, ensure quality and safety compliance and coordinate with contractors.",
     "B.E. in Civil Engineering\n3+ years site experience\nKnowledge of AutoCAD\nStrong leadership"),
    ("Mechanical Design Engineer", 5, "Engineering", "Full-time", "Chicago, USA", 70000, 100000, True,
     "Design mechanical systems using CAD tools and take them from concept to manufacturing.",
     "B.E. in Mechanical Engineering\nProficiency in SolidWorks\nUnderstanding of GD&T"),
    ("HR Business Partner", 5, "Human Resources", "Full-time", "Chicago, USA", 60000, 85000, False,
     "Partner with business leaders on talent strategy, employee engagement and organisational design.",
     "5+ years in HR\nStrong stakeholder management\nKnowledge of labour regulations"),
    ("Talent Acquisition Intern", 5, "Human Resources", "Internship", "Chicago, USA", 14000, 22000, False,
     "Support recruiters with sourcing, scheduling and candidate communication.",
     "Studying HR or business\nGood communication\nOrganised"),
    ("Cloud Support Engineer", 0, "Information Technology", "Part-time", "Bengaluru, India", 30000, 45000, False,
     "Provide technical support to enterprise customers on cloud infrastructure issues.",
     "Basic cloud knowledge (AWS/Azure)\nTroubleshooting skills\nClear written communication"),
    ("Brand Designer", 1, "Design & Creative", "Part-time", "London, UK", 30000, 50000, False,
     "Create brand identities, marketing visuals and style guides for new clients.",
     "Strong portfolio in branding\nProficiency in Adobe Creative Suite\nTypography skills"),
    ("Sales Development Representative", 3, "Marketing & Sales", "Full-time", "New York, USA", 50000, 75000, False,
     "Generate and qualify leads for our enterprise sales team through outbound outreach.",
     "1+ year in sales or lead generation\nExcellent communication\nResilience and curiosity"),
]

STATUS_POOL = ["Pending", "Pending", "Shortlisted", "Accepted", "Rejected"]


def make_demo_pdf(path, title, lines):
    """Write a small but valid one-page PDF (with xref table) for demo resumes."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    content = ["BT", "/F1 20 Tf", "72 720 Td", f"({esc(title)}) Tj", "/F1 12 Tf"]
    for line in lines:
        content.append("0 -22 Td")
        content.append(f"({esc(line)}) Tj")
    content.append("ET")
    stream = "\n".join(content)

    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = "%PDF-1.4\n"
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref_pos = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n"
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
    with open(path, "wb") as fh:
        fh.write(out.encode("latin-1"))


def create_admin(name, email, password):
    user = User(name=name, email=email.lower(), role="admin")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def seed_demo():
    """Populate the database with an admin, employers, job seekers, jobs and applications."""
    rng = random.Random(42)
    now = datetime.utcnow()
    resume_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "resumes")
    os.makedirs(resume_dir, exist_ok=True)

    admin = User(name=ADMIN["name"], email=ADMIN["email"], role="admin")
    admin.set_password(ADMIN["password"])
    db.session.add(admin)

    companies = []
    for name, email, pwd, cname, industry, loc, size, desc, site in EMPLOYERS:
        user = User(name=name, email=email, role="employer",
                    created_at=now - timedelta(days=rng.randint(20, 60)))
        user.set_password(pwd)
        db.session.add(user)
        db.session.flush()
        emp = Employer(user_id=user.id, designation="Talent Acquisition Lead",
                       phone="+1 555 010 %04d" % rng.randint(0, 9999))
        db.session.add(emp)
        db.session.flush()
        company = Company(employer_id=emp.id, name=cname, industry=industry, location=loc,
                          size=size, description=desc, website=site)
        db.session.add(company)
        db.session.flush()
        companies.append(company)

    seekers = []
    for name, email, pwd, headline, loc, skills, exp, edu, bio in SEEKERS:
        user = User(name=name, email=email, role="seeker",
                    created_at=now - timedelta(days=rng.randint(5, 40)))
        user.set_password(pwd)
        db.session.add(user)
        db.session.flush()
        fname = f"{uuid.uuid4().hex}.pdf"
        make_demo_pdf(os.path.join(resume_dir, fname), f"{name} - Resume",
                      [headline, f"Location: {loc}", f"Skills: {skills}",
                       f"Education: {edu}", f"Experience: {exp} years", "(Demo resume)"])
        seeker = JobSeeker(user_id=user.id, headline=headline, location=loc, skills=skills,
                           experience_years=exp, education=edu, bio=bio,
                           phone="+91 98765 4%04d" % rng.randint(0, 9999), resume_filename=fname)
        db.session.add(seeker)
        db.session.flush()
        seekers.append(seeker)

    jobs = []
    for i, (title, ci, cat, jtype, loc, smin, smax, featured, desc, req) in enumerate(JOBS):
        job = Job(company_id=companies[ci].id, title=title, category=cat, job_type=jtype,
                  location=loc, salary_min=smin, salary_max=smax, featured=featured,
                  description=desc, requirements=req,
                  deadline=(now + timedelta(days=rng.randint(10, 45))).date(),
                  created_at=now - timedelta(days=i, hours=rng.randint(0, 20)))
        db.session.add(job)
        jobs.append(job)
    db.session.flush()

    # Applications (unique per job/seeker pair)
    pairs = set()
    for seeker in seekers:
        for job in rng.sample(jobs, 5):
            if (job.id, seeker.id) in pairs:
                continue
            pairs.add((job.id, seeker.id))
            fname = f"{uuid.uuid4().hex}.pdf"
            make_demo_pdf(os.path.join(resume_dir, fname), f"{seeker.user.name} - Resume",
                          [seeker.headline, f"Skills: {seeker.skills}", "(Demo resume)"])
            db.session.add(Application(
                job_id=job.id, seeker_id=seeker.id, resume_filename=fname,
                status=rng.choice(STATUS_POOL),
                cover_letter=f"Dear Hiring Team,\n\nI am excited to apply for the {job.title} position "
                             f"at {job.company.name}. With my background in {seeker.skills.split(',')[0]} "
                             f"and {seeker.experience_years} years of experience, I am confident I can "
                             f"contribute from day one.\n\nKind regards,\n{seeker.user.name}",
                applied_at=now - timedelta(days=rng.randint(0, 6), hours=rng.randint(0, 23))))
        for job in rng.sample(jobs, 3):
            db.session.add(SavedJob(job_id=job.id, seeker_id=seeker.id))

    db.session.add(ContactMessage(name="Rahul Nair", email="rahul@example.com",
                                  subject="Partnership enquiry",
                                  message="Hello, we are a placement agency interested in partnering with JobConnect."))

    for user in User.query.filter(User.role != "admin").all():
        db.session.add(Activity(user_id=user.id, message=f"{user.name} registered as {user.role}",
                                icon="fa-user-plus", created_at=user.created_at))
    for job in jobs[:8]:
        db.session.add(Activity(message=f"{job.company.name} posted a new job: '{job.title}'",
                                icon="fa-briefcase", created_at=job.created_at))
    db.session.commit()

import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

import jwt
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Application, Job, Resume, SavedJob, User
from .services.resume import clean_text, extract_text, match_profile, parse_resume


SECRET = os.getenv("JWT_SECRET", "development-only-change-this-secret")
ALGORITHM = "HS256"


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2)
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ApplicationRequest(BaseModel):
    job_id: int
    status: str = "Saved"


app = FastAPI(title="JobCompass AI", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the local database immediately so test clients and direct imports
# have the same schema as a normally started application.
Base.metadata.create_all(bind=engine)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
        return secrets.compare_digest(actual, digest)
    except ValueError:
        return False


def create_token(user_id: int) -> str:
    payload = {"sub": str(user_id), "exp": datetime.utcnow() + timedelta(days=7)}
    return jwt.encode(payload, SECRET, algorithm=ALGORITHM)


def current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Authentication required")
    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, SECRET, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(401, "Invalid or expired token")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(401, "User not found")
    return user


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    if db.scalar(select(Job).limit(1)) is None:
        demo_jobs = [
            ("Python Backend Developer", "Northstar Labs", "Bengaluru, India", "Build REST APIs and data services with Python, FastAPI, PostgreSQL, Docker and Git.", "Python,FastAPI,PostgreSQL,Docker,Git", "Redis,AWS", 1, "Software Engineering"),
            ("Junior AI/ML Engineer", "VectorWorks", "Hyderabad, India", "Develop NLP pipelines and machine learning services using Python, scikit-learn, TensorFlow and SQL.", "Python,Scikit-learn,SQL,TensorFlow", "FastAPI,Docker,PyTorch", 1, "Artificial Intelligence"),
            ("Data Analyst", "Bright Metrics", "Pune, India", "Create dashboards and perform exploratory analysis using SQL, Python, Pandas and Power BI.", "SQL,Python,Pandas,Power BI", "Tableau,Excel", 0, "Business Analytics"),
            ("Full Stack Developer", "Canvas Systems", "Remote", "Create responsive web applications using React, Node.js, Express.js, PostgreSQL and Git.", "React,Node.js,Express.js,PostgreSQL,Git", "Docker,TypeScript", 1, "Web Development"),
            ("DevOps Engineer", "CloudForge", "Chennai, India", "Automate deployment workflows with Linux, Docker, Kubernetes, AWS and CI/CD.", "Linux,Docker,Kubernetes,AWS,CI/CD", "Python,Terraform", 2, "DevOps"),
            ("Data Scientist", "Insight Foundry", "Mumbai, India", "Build predictive models and experimental analyses using Python, Pandas, SQL, statistics and Scikit-learn.", "Python,SQL,Pandas,Scikit-learn", "Statistics,TensorFlow,Tableau", 2, "Data Science"),
        ]
        for title, company, location, desc, required, preferred, exp, category in demo_jobs:
            db.add(Job(title=title, company=company, location=location, description=desc,
                       required_skills=required, preferred_skills=preferred,
                       experience_years=exp, employment_type="Full-time",
                       category=category, application_url=None, demonstration=True))
        db.commit()
    db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "database": "connected"}


@app.post("/api/auth/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(409, "An account with this email already exists")
    user = User(name=payload.name.strip(), email=payload.email.lower(), password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_token(user.id), "user": {"id": user.id, "name": user.name, "email": user.email}}


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": create_token(user.id), "user": {"id": user.id, "name": user.name, "email": user.email}}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email}


@app.post("/api/resumes/upload")
async def upload_resume(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith((".pdf", ".docx")):
        raise HTTPException(400, "Only PDF and DOCX files are supported")
    data = await file.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, "Resume exceeds the 10 MB limit")
    if not data:
        raise HTTPException(400, "Uploaded file is empty")
    try:
        text = clean_text(extract_text(file.filename, data))
    except Exception as exc:
        raise HTTPException(400, f"Unable to parse resume: {exc}")
    if len(text) < 40:
        raise HTTPException(422, "The resume contains too little readable text")
    parsed = parse_resume(text)
    resume = Resume(user_id=user.id, filename=file.filename, content=text, structured_data=json.dumps(parsed))
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return {"id": resume.id, "filename": resume.filename, "created_at": resume.created_at, "parsed": parsed}


@app.get("/api/resumes")
def list_resumes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    resumes = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc())).all()
    return [{"id": r.id, "filename": r.filename, "created_at": r.created_at, "parsed": json.loads(r.structured_data)} for r in resumes]


@app.get("/api/resumes/{resume_id}")
def get_resume(resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    return {"id": resume.id, "filename": resume.filename, "content": resume.content, "parsed": json.loads(resume.structured_data)}


@app.delete("/api/resumes/{resume_id}")
def delete_resume(resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    db.delete(resume)
    db.commit()
    return {"deleted": True}


@app.get("/api/jobs")
def list_jobs(q: str = "", location: str = "", category: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job)).all()
    result = []
    for job in jobs:
        haystack = f"{job.title} {job.company} {job.description}".lower()
        if q.lower() and q.lower() not in haystack:
            continue
        if location.lower() and location.lower() not in job.location.lower():
            continue
        if category and category.lower() not in job.category.lower():
            continue
        result.append(job)
    return [{
        "id": j.id, "title": j.title, "company": j.company, "location": j.location,
        "description": j.description, "required_skills": j.required_skills.split(","),
        "preferred_skills": j.preferred_skills.split(","), "experience_years": j.experience_years,
        "employment_type": j.employment_type, "category": j.category,
        "application_url": j.application_url, "demonstration": j.demonstration,
    } for j in result]


@app.get("/api/jobs/{job_id}")
def get_job(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return {"id": job.id, "title": job.title, "company": job.company, "location": job.location,
            "description": job.description, "required_skills": job.required_skills.split(","),
            "preferred_skills": job.preferred_skills.split(","), "experience_years": job.experience_years,
            "employment_type": job.employment_type, "category": job.category,
            "application_url": job.application_url, "demonstration": job.demonstration}


@app.get("/api/recommendations")
def recommendations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = db.scalar(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc()))
    if not resume:
        return []
    parsed = json.loads(resume.structured_data)
    jobs = db.scalars(select(Job)).all()
    ranked = []
    for job in jobs:
        job_skills = [x.strip() for x in job.required_skills.split(",")]
        match = match_profile(resume.content, job.description, parsed["skills"], job_skills)
        ranked.append({
            "job_id": job.id, "title": job.title, "company": job.company, "location": job.location,
            "category": job.category, "demonstration": job.demonstration, **match,
            "explanation": f"This role overlaps with {match['coverage']}% of your extracted required skills."
        })
    return sorted(ranked, key=lambda item: item["overall"], reverse=True)


@app.post("/api/jobs/match")
def job_match(resume_id: int, job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = db.get(Resume, resume_id)
    job = db.get(Job, job_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    if not job:
        raise HTTPException(404, "Job not found")
    parsed = json.loads(resume.structured_data)
    job_skills = [x.strip() for x in job.required_skills.split(",")]
    match = match_profile(resume.content, job.description, parsed["skills"], job_skills)
    return {"job": {"id": job.id, "title": job.title, "company": job.company}, **match}


@app.get("/api/skill-gaps")
def skill_gaps(job_id: Optional[int] = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = db.scalar(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc()))
    if not resume:
        return []
    parsed = json.loads(resume.structured_data)
    jobs = [db.get(Job, job_id)] if job_id else db.scalars(select(Job)).all()
    output = []
    for job in jobs:
        if not job:
            continue
        required = [x.strip() for x in job.required_skills.split(",")]
        preferred = [x.strip() for x in job.preferred_skills.split(",")]
        owned = set(parsed["skills"])
        missing_required = [x for x in required if x.lower() not in {v.lower() for v in owned}]
        missing_preferred = [x for x in preferred if x.lower() not in {v.lower() for v in owned}]
        matched = [x for x in required if x.lower() in {v.lower() for v in owned}]
        output.append({
            "job_id": job.id, "job_title": job.title,
            "matching": matched, "missing_mandatory": missing_required,
            "missing_preferred": missing_preferred,
            "learning_priority": missing_required[:5],
            "suggested_projects": [f"Build a small project using {skill}" for skill in missing_required[:3]],
        })
    return output


@app.post("/api/saved-jobs")
def save_job(payload: ApplicationRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Job, payload.job_id):
        raise HTTPException(404, "Job not found")
    existing = db.scalar(select(SavedJob).where(SavedJob.user_id == user.id, SavedJob.job_id == payload.job_id))
    if not existing:
        db.add(SavedJob(user_id=user.id, job_id=payload.job_id))
        db.commit()
    return {"saved": True}


@app.get("/api/saved-jobs")
def saved_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ids = db.scalars(select(SavedJob.job_id).where(SavedJob.user_id == user.id)).all()
    jobs = [db.get(Job, job_id) for job_id in ids]
    return [{"id": j.id, "title": j.title, "company": j.company, "location": j.location, "demonstration": j.demonstration} for j in jobs if j]


@app.delete("/api/saved-jobs/{job_id}")
def unsave_job(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    record = db.scalar(select(SavedJob).where(SavedJob.user_id == user.id, SavedJob.job_id == job_id))
    if record:
        db.delete(record)
        db.commit()
    return {"saved": False}


@app.post("/api/applications")
def create_application(payload: ApplicationRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Job, payload.job_id):
        raise HTTPException(404, "Job not found")
    record = Application(user_id=user.id, job_id=payload.job_id, status=payload.status)
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "job_id": record.job_id, "status": record.status}


@app.get("/api/applications")
def applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    records = db.scalars(select(Application).where(Application.user_id == user.id).order_by(Application.updated_at.desc())).all()
    return [{"id": r.id, "job_id": r.job_id, "job": db.get(Job, r.job_id).title if db.get(Job, r.job_id) else "Unknown",
             "status": r.status, "updated_at": r.updated_at} for r in records]


@app.patch("/api/applications/{application_id}")
def update_application(application_id: int, payload: ApplicationRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    record = db.get(Application, application_id)
    if not record or record.user_id != user.id:
        raise HTTPException(404, "Application not found")
    record.status = payload.status
    record.updated_at = datetime.utcnow()
    db.commit()
    return {"id": record.id, "status": record.status}


@app.get("/api/analytics/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    resumes = db.scalars(select(Resume).where(Resume.user_id == user.id)).all()
    saved_count = len(db.scalars(select(SavedJob).where(SavedJob.user_id == user.id)).all())
    applications = db.scalars(select(Application).where(Application.user_id == user.id)).all()
    skill_counts = {}
    for resume in resumes:
        for skill in json.loads(resume.structured_data)["skills"]:
            skill_counts[skill] = skill_counts.get(skill, 0) + 1
    top_skills = sorted(skill_counts.items(), key=lambda item: item[1], reverse=True)[:8]
    total_jobs = len(db.scalars(select(Job)).all())
    return {
        "total_resumes": len(resumes),
        "average_ats_score": 0,
        "recommended_jobs": total_jobs,
        "saved_jobs": saved_count,
        "applications": len(applications),
        "skill_distribution": [{"name": k, "value": v} for k, v in top_skills],
        "application_status": [
            {"name": status, "value": sum(1 for a in applications if a.status == status)}
            for status in sorted(set(a.status for a in applications))
        ],
    }

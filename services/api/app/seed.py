"""Reproducible corpus; no real companies, openings, or outcomes."""

import hashlib
import math
import re
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Job, JobEmbedding, Profile, User

MODEL_ID = "feature-hash-v1-128"
ANCHOR = date(2026, 11, 28)
PROFILE = {
    "name": "Alex Morgan",
    "synthetic": True,
    "skills": ["python", "fastapi", "postgresql", "pytorch", "agents", "docker"],
    "years_experience": 3,
    "seniority": "mid",
    "summary": "Synthetic engineer building Applied AI agents, backend services and evaluation infrastructure.",
}
ROLES = [
    (
        "Applied AI Engineer",
        ["python", "agents", "fastapi"],
        "Build agent infrastructure and reliable evaluation pipelines.",
        "ai infrastructure",
    ),
    (
        "AI Product Engineer",
        ["python", "react", "typescript"],
        "Build frontend-heavy AI experiences with React interfaces.",
        "frontend",
    ),
    (
        "Backend Engineer",
        ["python", "postgresql", "docker"],
        "Own distributed backend services and infrastructure.",
        "backend",
    ),
    (
        "ML Research Engineer",
        ["pytorch", "python", "statistics"],
        "Research model training and inference systems.",
        "machine learning",
    ),
    (
        "Frontend Engineer",
        ["react", "typescript", "css"],
        "Build frontend-heavy dashboards and design systems.",
        "frontend",
    ),
    ("Data Engineer", ["sql", "spark", "python"], "Build data ingestion and analytics pipelines.", "data"),
    (
        "Applied AI Intern",
        ["python", "agents"],
        "Support agent infrastructure experiments with mentorship.",
        "ai infrastructure",
    ),
    (
        "Platform Engineer",
        ["go", "kubernetes", "docker"],
        "Operate cloud reliability and platform infrastructure.",
        "infrastructure",
    ),
    (
        "Product Designer",
        ["figma", "research"],
        "Design user journeys and accessible product experiences.",
        "design",
    ),
    (
        "Security Engineer",
        ["python", "security", "linux"],
        "Protect cloud infrastructure and audit security controls.",
        "security",
    ),
]


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def embed(text: str) -> list[float]:
    vector = [0.0] * 128
    for token in tokens(text):
        digest = hashlib.sha256(token.encode()).digest()
        vector[int.from_bytes(digest[:2], "big") % 128] += 1 if digest[2] % 2 else -1
    norm = math.sqrt(sum(v * v for v in vector)) or 1
    return [v / norm for v in vector]


def corpus() -> list[dict]:
    jobs = []
    names = ["Aster", "Cedar", "Saffron", "Orbit", "Ember", "Morrow", "Finch", "Trellis"]
    for i in range(240):
        title, skills, description, focus = ROLES[i % 10]
        mode = ["remote", "onsite", "hybrid", "remote", "onsite", None][(i // 10) % 6]
        location = ["bengaluru", "gurugram", "mumbai", "london"][(i // 20) % 4]
        stage = ["seed", "series_a", "growth", "established"][(i // 60) % 4]
        salary = None if i % 11 == 0 else (0 if i % 10 == 6 and i % 3 == 0 else 1400000 + (i % 7) * 400000)
        job = {
            "id": f"syn-{i:03d}",
            "title": title,
            "company": f"{names[(i // 10) % 8]} {i // 8 + 1} Labs",
            "description": description,
            "required_skills": skills,
            "preferred_skills": ["evaluations", "communication"],
            "location": location if i % 17 else None,
            "work_mode": mode,
            "salary_min": salary,
            "salary_max": salary + 700000 if salary else salary,
            "currency": "INR",
            "seniority": "senior" if i % 5 == 3 else "mid",
            "employment_type": "internship" if i % 10 == 6 else "full_time",
            "company_stage": stage,
            "industry": "ai" if i % 10 < 4 else "software",
            "work_authorization": None if i % 9 == 0 else "india",
            "posted_date": (ANCHOR - timedelta(days=i % 40)).isoformat(),
            "expired": i % 29 == 0,
            "focus": focus,
            "synthetic": True,
            "source": {"type": "synthetic", "reference": f"dataset:v1:{i}", "url": None},
        }
        jobs.append(job)
    return jobs


def seed(session: Session, user_id: str = "demo") -> User:
    if not session.scalar(select(func.count()).select_from(Job)):
        for job in corpus():
            text = " ".join([job["title"], job["description"], *job["required_skills"], job["focus"]])
            session.add(
                Job(id=job["id"], title=job["title"], company=job["company"], data=job, search_text=text)
            )
            session.flush()
            session.add(JobEmbedding(job_id=job["id"], model_id=MODEL_ID, embedding=embed(text)))
    user = session.get(User, user_id)
    if user is None:
        user = User(id=user_id, name="Alex Morgan · synthetic")
        session.add(user)
        session.flush()
        session.add(Profile(user_id=user_id, data=PROFILE))
    session.flush()
    return user


if __name__ == "__main__":
    from app.db import SessionLocal

    with SessionLocal.begin() as session:
        seed(session)
    print("Seeded 240 synthetic jobs and demo candidate.")

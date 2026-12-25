import io
import re
from typing import Iterable
import fitz
from docx import Document


SKILL_TAXONOMY = {
    "programming_languages": ["Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Go", "Rust", "SQL", "R", "PHP", "Kotlin", "Swift"],
    "frameworks": ["React", "React.js", "Angular", "Vue", "Next.js", "Django", "FastAPI", "Flask", "Spring", "Express", "Express.js", "Node.js", "TensorFlow", "PyTorch", "Pandas", "Scikit-learn"],
    "databases": ["PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Oracle", "SQL Server"],
    "tools": ["Git", "GitHub", "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Linux", "Jira", "CI/CD", "Power BI", "Tableau"],
}
ALIASES = {"node": "Node.js", "reactjs": "React", "express": "Express.js", "postgres": "PostgreSQL", "sklearn": "Scikit-learn", "tf": "TensorFlow"}


def extract_text(filename: str, data: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        text = []
        with fitz.open(stream=data, filetype="pdf") as doc:
            for page in doc:
                text.append(page.get_text())
        return "\n".join(text)
    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)
    raise ValueError("Only PDF and DOCX resume files are supported")


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_skills(text: str) -> dict[str, list[str]]:
    result = {category: [] for category in SKILL_TAXONOMY}
    haystack = re.sub(r"[^a-zA-Z0-9+#./_-]+", " ", text).lower()
    for category, skills in SKILL_TAXONOMY.items():
        found = set()
        for skill in skills:
            normalized = skill.lower().replace(".js", " js")
            words = re.escape(normalized).replace(r"\ ", r"\s+")
            if re.search(rf"(?:^|[^a-z0-9]){words}(?:[^a-z0-9]|$)", haystack):
                found.add(skill)
        for alias, canonical in ALIASES.items():
            if re.search(rf"(?:^|[^a-z0-9]){alias}(?:[^a-z0-9]|$)", haystack):
                if canonical in sum(SKILL_TAXONOMY.values(), []):
                    for category_name, category_skills in SKILL_TAXONOMY.items():
                        if canonical in category_skills:
                            found.add(canonical)
                            break
        result[category] = sorted(found)
    return result


def parse_resume(text: str) -> dict:
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(?:\+?\d[\d\s().-]{8,}\d)", text)
    linkedin_match = re.search(r"https?://(?:www\.)?linkedin\.com/[^\s]+|linkedin\.com/[^\s]+", text, re.I)
    github_match = re.search(r"https?://(?:www\.)?github\.com/[^\s]+|github\.com/[^\s]+", text, re.I)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = lines[0][:120] if lines else "Candidate"
    skills = extract_skills(text)
    flat_skills = sorted({s for values in skills.values() for s in values})
    return {
        "name": name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "linkedin": linkedin_match.group(0) if linkedin_match else None,
        "github": github_match.group(0) if github_match else None,
        "skills": flat_skills,
        "skill_categories": skills,
        "summary": text[:500],
    }


def match_profile(resume_text: str, job_description: str, resume_skills: Iterable[str], job_skills: Iterable[str]) -> dict:
    resume_words = set(re.findall(r"[a-zA-Z0-9+#]+", resume_text.lower()))
    job_words = set(re.findall(r"[a-zA-Z0-9+#]+", job_description.lower()))
    overlap = resume_words & job_words
    tfidf_score = len(overlap) / max(len(job_words), 1)
    resume_set = {str(s).lower() for s in resume_skills}
    required_set = {str(s).lower() for s in job_skills}
    matches = sorted({s for s in resume_set & required_set})
    missing = sorted(required_set - resume_set)
    coverage = len(matches) / max(len(required_set), 1)
    overall = round((tfidf_score * 100 * 0.45) + (coverage * 100 * 0.55))
    return {
        "overall": min(100, overall),
        "tfidf_score": round(tfidf_score * 100),
        "semantic_score": round((tfidf_score * 55 + coverage * 45) * 100) / 100,
        "matching_skills": matches,
        "missing_skills": missing,
        "coverage": round(coverage * 100),
    }

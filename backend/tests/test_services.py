from app.services.resume import extract_skills, match_profile


def test_skill_extraction_normalizes_aliases():
    skills = extract_skills("Built React and Node applications with PostgreSQL")
    assert "React" in skills["frameworks"]
    assert "Node.js" in skills["frameworks"]
    assert "PostgreSQL" in skills["databases"]


def test_skill_gap_match_is_deterministic():
    result = match_profile(
        "Python SQL Pandas",
        "Python SQL Scikit-learn Docker",
        ["Python", "SQL", "Pandas"],
        ["Python", "SQL", "Scikit-learn", "Docker"],
    )
    assert result["matching_skills"] == ["python", "sql"]
    assert set(result["missing_skills"]) == {"docker", "scikit-learn"}

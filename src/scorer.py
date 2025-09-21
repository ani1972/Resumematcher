from datetime import datetime

CITY_TIER_MAPPING = {
    "Tier-1": ["Mumbai", "Bangalore", "Chennai", "Delhi"],
    "Tier-2": ["Madurai", "Coimbatore", "Pune", "Hyderabad", "Trichy", "Tiruchirappalli"],
    "Tier-3": ["Salem", "Tirunelveli", "Smalltown"]
}


def parse_date(date_str: str):
    if not date_str:
        return None
    for fmt in ("%Y-%m", "%b %Y", "%B %Y", "%Y"):
        try:
            return datetime.strptime(date_str, fmt)
        except:
            continue
    return None


def skill_in_text(skill: str, text: str) -> bool:
    skill_lower = skill.lower().replace("(", "").replace(")", "")
    text_lower = text.lower()
    variants = [
        skill_lower,
        skill_lower.rstrip('s'),
        skill_lower.replace('rest', 'restful'),
        skill_lower.replace('restful', 'rest')
    ]
    for v in variants:
        if v in text_lower:
            return True
    words = skill_lower.split()
    if all(word in text_lower for word in words):
        return True
    return False


def compute_scores(parsed_resume: dict, job_desc: dict) -> dict:
    required_skills = job_desc.get("Required_Skills", [])
    optional_skills = job_desc.get("Optional_Skills", [])

    resume_text = parsed_resume.get("text", "")

    matched_required_skills = [
        s for s in required_skills if skill_in_text(s, resume_text)]
    missing_required_skills = [
        s for s in required_skills if s not in matched_required_skills]
    matched_optional_skills = [
        s for s in optional_skills if skill_in_text(s, resume_text)]

    required_score = len(matched_required_skills) / \
        max(len(required_skills), 1)
    optional_score = len(matched_optional_skills) / \
        max(len(optional_skills), 1)

    education_score = 1.0 if any(ed.lower() in parsed_resume.get(
        "text", "").lower() for ed in ["b.tech", "be", "mca", "bsc", "b.sc"]) else 0.0

    experience_score = min(parsed_resume.get(
        "experience_months", 0) / (job_desc.get("Minimum_Experience_Years", 2)*12), 1.0)

    job_keywords = required_skills + optional_skills
    keywords_matched = [
        kw for kw in job_keywords if skill_in_text(kw, resume_text)]
    keyword_score = len(keywords_matched)/max(len(job_keywords), 1)

    # Longest tenure
    longest_tenure = 0
    for job in parsed_resume.get("work_history", []):
        start = parse_date(job.get("start_date"))
        end = parse_date(job.get("end_date")) or datetime.now()
        if start and end:
            months = (end.year - start.year)*12 + (end.month - start.month)
            longest_tenure = max(longest_tenure, months)
    tenure_score = min(longest_tenure/36, 1.0)

    # City tier match
    candidate_city = parsed_resume.get("city")
    job_city_tier = job_desc.get("City_Tier", "")
    city_tier_match = candidate_city in CITY_TIER_MAPPING.get(
        job_city_tier, [])

    city_bonus = 0.05 if candidate_city in CITY_TIER_MAPPING.get(
        "Tier-3", []) else 0.0

    weights = {
        "required": 0.4, "optional": 0.1, "experience": 0.18, "education": 0.1,
        "soft": 0.05, "keywords": 0.05, "tenure": 0.07
    }

    soft_score = 0.0
    weighted_sum = (
        required_score*weights["required"] +
        optional_score*weights["optional"] +
        experience_score*weights["experience"] +
        education_score*weights["education"] +
        soft_score*weights["soft"] +
        keyword_score*weights["keywords"] +
        tenure_score*weights["tenure"]
    )

    final_score = round(min(weighted_sum + city_bonus, 1.0)*100)

    return {
        "candidate_name": parsed_resume.get("candidate_name"),
        "matched_required_skills": matched_required_skills,
        "missing_required_skills": missing_required_skills,
        "matched_optional_skills": matched_optional_skills,
        "education_match": education_score,
        "experience_match": experience_score,
        "keywords_matched": keywords_matched,
        "soft_skills_match": soft_score,
        "resume_summary": parsed_resume.get("resume_summary"),
        "match_score": round(weighted_sum, 2),
        "city_tier_match": city_tier_match,
        "longest_tenure_months": longest_tenure,
        "final_score": final_score
    }

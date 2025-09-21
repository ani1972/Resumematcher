# src/llm_client.py
import re
import json
from datetime import datetime

# ---------------- Configuration ----------------
USE_GPT = False  # True to call GPT, False to use local scoring
# GPT_API_KEY = ""
if USE_GPT:
    import openai
    # openai.api_key = GPT_API_KEY

CITY_TIER_MAPPING = {
    "Chennai": "Tier-1",
    "Bangalore": "Tier-1",
    "Hyderabad": "Tier-1",
    "Mumbai": "Tier-1",
    "Delhi": "Tier-1",
    "Trichy": "Tier-2",
    "Tiruchirappalli": "Tier-2",
    "Coimbatore": "Tier-2",
    "Madurai": "Tier-2",
    "Tier-3": ["Smalltown", "Village"]
}

SOFT_SKILLS = [
    "communication", "leadership", "team player",
    "ownership", "teamwork", "problem solving"
]

# ---------------- Helpers ----------------


def extract_candidate_name(text: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if lines:
        name_line = re.sub(r'\S+@\S+', '', lines[0])  # remove email
        name_line = re.sub(r'\d+', '', name_line)     # remove numbers
        return name_line.strip() or "Unknown"
    return "Unknown"


def extract_email(text: str) -> str:
    match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    return match.group(0) if match else "NA"


def extract_city(text: str, job_city: str) -> str:
    text_lower = text.lower()
    found_city = None
    for city in CITY_TIER_MAPPING.keys():
        if re.search(rf"\b{re.escape(city.lower())}\b", text_lower):
            found_city = city
    return found_city or job_city


def extract_experience_years(text: str) -> int:
    matches = re.findall(r'(\d+)\s*(?:\+?\s*years?|yrs?)', text.lower())
    return max(map(int, matches)) if matches else 0


def compute_longest_tenure(text: str) -> int:
    months_map = {m[:3].lower(): i for i, m in enumerate([
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ], start=1)}
    longest = 0
    now = datetime.now()
    ranges = re.findall(
        r'([A-Za-z]{3,9}\s*\d{4}|\d{4})\s*[-–]\s*([A-Za-z]{3,9}\s*\d{4}|Present|\d{4})',
        text
    )
    for start, end in ranges:
        try:
            # Start
            if re.match(r'\d{4}', start):
                s = datetime(int(start), 1, 1)
            else:
                m, y = start.split()
                s = datetime(int(y), months_map[m[:3].lower()], 1)
            # End
            if end.lower() == "present":
                e = now
            elif re.match(r'\d{4}', end):
                e = datetime(int(end), 1, 1)
            else:
                m, y = end.split()
                e = datetime(int(y), months_map[m[:3].lower()], 1)
            months = (e.year - s.year) * 12 + (e.month - s.month)
            longest = max(longest, months)
        except:
            continue
    return longest


def skill_in_text(skill: str, text: str) -> bool:
    text_lower = text.lower()
    parts = [p.strip() for p in re.split(r'\s+or\s+', skill, flags=re.I)]
    for p in parts:
        if p.lower() in text_lower or all(word.lower() in text_lower for word in p.split()):
            return True
    return False

# ---------------- Main ----------------


def get_match_report(resume_text: str, job_desc: dict) -> dict:
    if USE_GPT:
        try:
            prompt_text = f"Job Description: {json.dumps(job_desc)}\nResume: {resume_text}\nReturn JSON with all match fields."
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt_text}],
                temperature=0
            )
            content = response.choices[0].message.content.strip()
            return json.loads(content)
        except Exception as e:
            print("GPT call failed:", e)

    # --- Local scoring ---
    resume_lower = resume_text.lower()
    candidate_name = extract_candidate_name(resume_text)
    email = extract_email(resume_text)
    city = extract_city(resume_text, job_desc.get("Location", "Unknown"))
    city_tier = CITY_TIER_MAPPING.get(city, "Tier-3")
    city_tier_match = (city_tier == job_desc.get("City_Tier", "Unknown"))
    resume_summary = f"{candidate_name} | {city} | {email}"

    # Skills
    required_skills = job_desc.get("Required_Skills", [])
    optional_skills = job_desc.get("Optional_Skills", [])
    matched_required_skills = [
        s for s in required_skills if skill_in_text(s, resume_text)]
    missing_required_skills = [
        s for s in required_skills if s not in matched_required_skills]
    matched_optional_skills = [
        s for s in optional_skills if skill_in_text(s, resume_text)]

    # Education
    education_match = 1.0 if re.search(
        r"(b\.?\s?tech|be|mca|msc|bsc)", resume_text.lower()) else 0.0

    # Experience
    resume_exp_years = extract_experience_years(resume_text)
    jd_exp_years = job_desc.get("Minimum_Experience_Years", 0)
    experience_match = min(resume_exp_years / jd_exp_years,
                           1.0) if jd_exp_years else 0.0

    # Soft skills
    soft_skills_match = sum(
        1 for s in SOFT_SKILLS if s in resume_lower) / len(SOFT_SKILLS)

    # Tenure
    longest_tenure_months = compute_longest_tenure(resume_text)
    tenure_score = min(longest_tenure_months / 36, 1.0)

    # City score with Tier-3 bonus
    city_score = 1.0 if city_tier_match else 0.0
    if city_tier == "Tier-3":
        city_score += 0.1

    # Match score heuristic
    weights = {
        "required": 0.35,
        "optional": 0.1,
        "experience": 0.2,
        "education": 0.1,
        "soft": 0.05,
        "tenure": 0.1,
        "city": 0.1
    }
    match_score = round(
        len(matched_required_skills)/max(len(required_skills), 1)*weights["required"] +
        len(matched_optional_skills)/max(len(optional_skills), 1)*weights["optional"] +
        experience_match*weights["experience"] +
        education_match*weights["education"] +
        soft_skills_match*weights["soft"] +
        tenure_score*weights["tenure"] +
        city_score*weights["city"], 2
    )
    final_score = round(match_score * 100)

    return {
        "candidate_name": candidate_name,
        "matched_required_skills": matched_required_skills,
        "missing_required_skills": missing_required_skills,
        "matched_optional_skills": matched_optional_skills,
        "education_match": education_match,
        "experience_match": experience_match,
        "keywords_matched": matched_required_skills + matched_optional_skills,
        "soft_skills_match": soft_skills_match,
        "resume_summary": resume_summary,
        "match_score": match_score,
        "city": city,
        "city_tier": city_tier,
        "city_tier_match": city_tier_match,
        "longest_tenure_months": longest_tenure_months,
        "final_score": final_score
    }

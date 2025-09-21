# src/parser.py
import re
from datetime import datetime
import os

# Toggle GPT usage here
USE_GPT = False

if USE_GPT:
    import openai
    # Provide your GPT API key here
   # openai.api_key = ""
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


def parse_resume_text(text: str) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = lines[0] if lines else "Unknown"

    email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    email = email_match.group(0) if email_match else "N/A"

    city = None
    text_lower = text.lower()
    for c in CITY_TIER_MAPPING.keys():
        if re.search(rf"\b{re.escape(c.lower())}\b", text_lower):
            city = c

    # Flexible skill extraction
    skills_found = re.findall(r'\b[A-Za-z][A-Za-z0-9/\+#]+\b', text)
    skills = list(set(skills_found))

    # Experience extraction
    experience_months = 0
    exp_matches = re.findall(r'(\d+)\s*(?:\+?\s*years?|yrs?)', text_lower)
    if exp_matches:
        experience_months = max(int(m) for m in exp_matches) * 12

    # Work history for tenure
    work_history = []
    date_ranges = re.findall(
        r'([A-Za-z]{3,9}\s*\d{4}|\d{4})\s*[-–]\s*([A-Za-z]{3,9}\s*\d{4}|Present|\d{4})',
        text
    )
    for start, end in date_ranges:
        work_history.append({"start_date": start, "end_date": end})

    resume_summary = f"{name} | {city if city else 'Unknown'} | {email}"

    return {
        "candidate_name": name,
        "city": city if city else "Unknown",
        "city_tier": CITY_TIER_MAPPING.get(city, "Tier-3") if city else "Tier-3",
        "skills": skills,
        "experience_months": experience_months,
        "work_history": work_history,
        "resume_summary": resume_summary,
        "text": text
    }


def call_gpt(prompt_text: str):
    if USE_GPT:
        try:
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt_text}],
                temperature=0
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print("GPT call failed:", e)
    return None

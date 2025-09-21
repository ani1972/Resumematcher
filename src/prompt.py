# src/prompt.py

def build_prompt(job_desc: dict, resume_text: str) -> str:
    """
    Build a text prompt for GPT to generate a structured JSON resume match report.
    Ensures all required fields are returned, especially matched skills.
    """
    job_title = job_desc.get("Job_Title", "")
    location = job_desc.get("Location", "")
    city_tier = job_desc.get("City_Tier", "")
    required_skills = job_desc.get("Required_Skills", [])
    optional_skills = job_desc.get("Optional_Skills", [])

    prompt = f"""
You are an expert AI assistant for evaluating resumes for the job below.
Return only a strict JSON object with the fields **exactly as listed**:

matched_required_skills, missing_required_skills, matched_optional_skills,
education_match, experience_match, keywords_matched, soft_skills_match,
resume_summary, match_score, city_tier_match, longest_tenure_months, final_score

Do not include any extra text or explanation.

--- JOB DESCRIPTION ---
Title: {job_title}
Location: {location}
City_Tier: {city_tier}
Required_Skills: {', '.join(required_skills)}
Optional_Skills: {', '.join(optional_skills)}

--- RESUME TEXT ---
{resume_text}

Instructions:
1. candidate_name: full name from resume.
2. matched_required_skills: list of all required skills present in the resume.
3. missing_required_skills: list of required skills missing from resume.
4. matched_optional_skills: list of optional skills present in the resume.
5. keywords_matched: union of matched_required_skills and matched_optional_skills.
6. education_match: 0.0–1.0 based on how well education matches JD.
7. experience_match: 0.0–1.0 based on relevant work experience.
8. soft_skills_match: 0.0–1.0 for soft skills present in resume (communication, teamwork, leadership, problem solving, etc.)
9. resume_summary: 1–3 sentence summary of candidate background.
10. match_score: numeric between 0–1 summarizing overall match.
11. city_tier_match: true/false if candidate city matches job city tier.
12. longest_tenure_months: longest duration (in months) employed in a single job.
13. final_score: integer 0–100 summarizing overall match.

Important: Focus on **detecting all skills from Required_Skills and Optional_Skills** in the resume text. Ensure matched_required_skills is not empty if the resume contains these skills.
"""
    return prompt.strip()

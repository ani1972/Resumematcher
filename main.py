# main.py
import os
from src import ingest, parser, scorer, reporter, job

RESUME_DIR = "resumes"
REPORT_DIR = "reports"
JOB_FILE = "job_description.yml"


def main():
    os.makedirs(REPORT_DIR, exist_ok=True)

    # Load job description
    try:
        job_desc = job.load_job(JOB_FILE)
        print("Job description loaded")
    except Exception as e:
        print(f"Failed to load job description: {e}")
        return

    # Get resumes
    try:
        resume_files = ingest.get_resume_files(RESUME_DIR)
        print(f"Found {len(resume_files)} resumes")
    except Exception as e:
        print(f"Failed to list resumes: {e}")
        return

    # Process each resume
    for resume_path in resume_files:
        print(f"Processing {resume_path}...")
        try:
            # Extract text
            resume_text = ingest.extract_text(resume_path)

            # Parse resume to structured info
            parsed_resume = parser.parse_resume_text(resume_text)

            # Compute scores and final report
            match_report = scorer.compute_scores(parsed_resume, job_desc)

            # Use candidate name for filename (fallback to file basename)
            candidate_name = match_report.get("candidate_name") or os.path.splitext(
                os.path.basename(resume_path))[0]
            filename = f"{candidate_name.replace(' ', '_')}.json"

            # Save report
            reporter.save_report(
                match_report, os.path.join(REPORT_DIR, filename))
            print(f"Report saved: {filename}")

        except Exception as e:
            # Save error report
            err_filename = os.path.join(
                REPORT_DIR, "errors", f"{os.path.basename(resume_path)}.error.json")
            os.makedirs(os.path.dirname(err_filename), exist_ok=True)
            reporter.save_report({"error": str(e)}, err_filename)
            print(f"Error processing {resume_path}: {e}")


if __name__ == "__main__":
    main()

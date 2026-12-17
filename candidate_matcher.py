
import re

from pathlib import Path
from resume_parser import parse_resume
from config import CLIENTS_DIR


def calculate_skill_match(candidate_skills, required_skills):
    """Calculate the percentage of required skills matched."""

    if not required_skills:
        return 0, []

    candidate_skills = {
        skill.lower() for skill in candidate_skills
    }

    matched_skills = [
        skill for skill in required_skills
        if skill.lower() in candidate_skills
    ]

    score = (
        len(matched_skills) / len(required_skills)
    ) * 100

    return round(score, 2), matched_skills


def calculate_experience_match(candidate_experience, required_years):
    """Calculate experience match percentage."""

    if required_years <= 0:
        return 100, 0

    # Extract years of experience from resume text.
    match = re.search(
        r"(\d+(?:\.\d+)?)\+?\s+years?\s+of\s+experience",
        str(candidate_experience),
        re.IGNORECASE
    )

    if not match:
        return 0, 0

    candidate_years = float(match.group(1))

    score = min(
        (candidate_years / required_years) * 100,
        100
    )

    return round(score, 2), candidate_years


def calculate_overall_score(skill_score, experience_score):
    """Calculate weighted overall matching score."""

    overall_score = (
        (0.70 * skill_score) +
        (0.30 * experience_score)
    )

    return round(overall_score, 2)


def classify_match(score):
    """Classify candidate based on overall score."""

    if score >= 80:
        return "Strong Match"

    elif score >= 60:
        return "Moderate Match"

    else:
        return "Low Match"


def match_candidate(candidate_profile, job_requirements):
    """Compare candidate profile against job requirements."""

    candidate_skills = candidate_profile.get("skills", [])

    required_skills = job_requirements.get(
        "required_skills", []
    )

    skill_score, matched_skills = calculate_skill_match(
        candidate_skills,
        required_skills
    )

    missing_skills = [
        skill for skill in required_skills
        if skill.lower() not in {
            item.lower() for item in matched_skills
        }
    ]

    experience_score, candidate_years = calculate_experience_match(
        candidate_profile.get("resume_text", ""),
        job_requirements.get("required_years", 0)
    )

    overall_score = calculate_overall_score(
        skill_score,
        experience_score
    )

    classification = classify_match(overall_score)

    return {
        "candidate_name": candidate_profile.get("name"),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "skill_score": skill_score,
        "candidate_experience": candidate_years,
        "required_experience": job_requirements.get(
            "required_years", 0
        ),
        "experience_score": experience_score,
        "overall_score": overall_score,
        "classification": classification
    }


def display_match_result(result):
    """Display candidate-job matching results."""

    print("\n========== CANDIDATE JOB MATCH ==========")

    print(f"Candidate: {result['candidate_name']}")

    print("\nMatched Skills:")
    print(", ".join(result["matched_skills"]) or "None")

    print("\nMissing Skills:")
    print(", ".join(result["missing_skills"]) or "None")

    print("\nSkill Match:", f"{result['skill_score']}%")

    print(
        "Candidate Experience:",
        f"{result['candidate_experience']} years"
    )

    print(
        "Required Experience:",
        f"{result['required_experience']} years"
    )

    print(
        "Experience Match:",
        f"{result['experience_score']}%"
    )

    print("\nOverall Match:", f"{result['overall_score']}%")

    print("Classification:", result["classification"])

    print("=" * 42)


if __name__ == "__main__":

    # Load candidate resume
    resume_file = CLIENTS_DIR / "demo_resume.pdf"

    candidate = parse_resume(resume_file)

    # Sample job requirements for testing
    job_requirements = {
        "required_skills": [
            "Python",
            "Java",
            "SQL",
            "Spring Boot"
        ],
        "required_years": 2
    }

    # Calculate candidate-job match
    result = match_candidate(
        candidate,
        job_requirements
    )

    # Display results
    display_match_result(result)

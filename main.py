
import re
import hashlib
from pathlib import Path
import time
from config import CLIENTS_DIR, DEFAULT_CANDIDATE

from candidate_manager import get_candidate
from linkedin_scraper import collect_posts
from job_filter import filter_posts
from recruiter_extractor import (
    process_recruiter_contacts,
    display_recruiters
)

from database_manager import (
    initialize_database,
    save_job_post,
    save_recruiter,
    link_recruiter_to_post,
    display_database_summary
)

from resume_parser import parse_resume, KNOWN_SKILLS
from candidate_matcher import (
    match_candidate,
    display_match_result
)

from resume_customizer import (
    customize_resume,
    save_customized_resume
)

from email_generator import (
    generate_email,
    parse_generated_email,
    save_email_draft,
    display_email
)


# =========================================================
# PROJECT CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

POSTS_FILE = BASE_DIR / "data" / "sample_posts.json"

DRAFT_DIR = BASE_DIR / "email_drafts"

# Minimum candidate-job match required for email generation.
MINIMUM_MATCH_SCORE = 60


# =========================================================
# RESUME LOADING
# =========================================================

def load_candidate_resume(candidate_config):
    """Load and parse the candidate's original resume."""

    configured_path = candidate_config.get("resume_path")

    possible_paths = []

    if configured_path:
        possible_paths.append(Path(configured_path))

    candidate_id = candidate_config.get(
        "candidate_id",
        DEFAULT_CANDIDATE
    )

    # Fallback locations for the demo candidate.
    if candidate_id == DEFAULT_CANDIDATE:
        possible_paths.extend([
            CLIENTS_DIR / "demo_resume.pdf",
            CLIENTS_DIR / "demo_resume.docx"
        ])

    resume_file = next(
        (path for path in possible_paths if path.exists()),
        None
    )

    if resume_file is None:
        raise FileNotFoundError(
            "Candidate resume not found. Check the resume_path "
            "in candidate_manager.py and the clients folder."
        )

    print(f"\nLoading resume: {resume_file.name}")

    candidate_profile = parse_resume(resume_file)

    # Preserve the configured candidate ID and target roles.
    candidate_profile["candidate_id"] = candidate_id
    candidate_profile["target_roles"] = candidate_config.get(
        "target_roles", []
    )

    candidate_profile["resume_path"] = resume_file

    if not candidate_profile.get("resume_text", "").strip():
        raise ValueError(
            "No readable text could be extracted from the resume."
        )

    print("Candidate resume loaded successfully.")
    print(f"Candidate: {candidate_profile['name']}")
    print(f"Skills found: {len(candidate_profile['skills'])}")

    return candidate_profile


# =========================================================
# JOB REQUIREMENT EXTRACTION
# =========================================================

def extract_job_requirements(post):
    """Extract recognizable skills and experience requirements."""

    description = post.get("text", "")

    required_skills = [
        skill
        for skill in KNOWN_SKILLS
        if re.search(
            r"(?<!\w)" + re.escape(skill) + r"(?!\w)",
            description,
            re.IGNORECASE
        )
    ]

    experience_match = re.search(
        r"(\d+(?:\.\d+)?)\+?\s+years?\s+of\s+experience",
        description,
        re.IGNORECASE
    )

    required_years = (
        float(experience_match.group(1))
        if experience_match
        else 0
    )

    return {
        "required_skills": required_skills,
        "required_years": required_years
    }


def get_job_title(post, candidate):
    """Identify the matching target role from the recruitment post."""

    description = post.get("text", "").lower()

    for role in candidate.get("target_roles", []):

        if role.lower() in description:
            return role

    return "Technical Opportunity"


def build_job_information(post, candidate):
    """Convert a recruitment post into email-generator job data."""

    return {
        "title": get_job_title(post, candidate),
        "job_type": post.get("job_type", "Unknown"),
        "location": post.get("location", "Not specified"),
        "description": post.get("text", "")
    }


# =========================================================
# DATABASE STORAGE
# =========================================================

def store_recruitment_data(posts, recruiters):
    """Save qualified posts and recruiter contacts in SQLite."""

    print("\n========== SAVING DATABASE RECORDS ==========")

    saved_posts = 0
    saved_recruiters = 0

    for post in posts:

        post_url = post.get("url")

        if not post_url:
            print("Skipping database storage: post URL is missing.")
            continue

        try:
            job_post_id = save_job_post(post)
            saved_posts += 1

            matching_recruiters = [
                recruiter
                for recruiter in recruiters
                if recruiter.get("post_url") == post_url
            ]

            for recruiter in matching_recruiters:

                recruiter_ids = save_recruiter(recruiter)

                for recruiter_id in recruiter_ids:

                    link_recruiter_to_post(
                        recruiter_id,
                        job_post_id
                    )

                    saved_recruiters += 1

        except Exception as error:
            print(f"Database storage error: {error}")

    print(f"Posts processed: {saved_posts}")
    print(f"Recruiter records processed: {saved_recruiters}")


# =========================================================
# DUPLICATE DRAFT PREVENTION
# =========================================================

def get_draft_path(candidate_name, recruiter_name, post_url):
    """Calculate the expected draft filename."""

    safe_candidate = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        str(candidate_name)
    ).strip("_") or "Candidate"

    unique_suffix = hashlib.sha256(
        post_url.encode("utf-8")
    ).hexdigest()[:10]

    unique_recruiter = f"{recruiter_name}_{unique_suffix}"

    safe_recruiter = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        unique_recruiter
    ).strip("_") or "Recruiter"

    return DRAFT_DIR / (
        f"{safe_candidate}_{safe_recruiter}.txt"
    )


# =========================================================
# CANDIDATE MATCHING
# =========================================================

def evaluate_candidate(post, candidate):
    """Calculate the candidate's match against one opportunity."""

    requirements = extract_job_requirements(post)

    if not requirements["required_skills"]:
        print(
            "\nSkipping match: no recognizable required skills "
            "were found in this post."
        )
        return None

    result = match_candidate(
        candidate,
        requirements
    )

    display_match_result(result)

    return result


# =========================================================
# RESUME CUSTOMIZATION
# =========================================================


def customize_candidate_resume(candidate, job):
    """Generate a customized resume with retry handling."""

    print("\n========== RESUME CUSTOMIZATION ==========")

    max_attempts = 3

    for attempt in range(1, max_attempts + 1):

        try:
            print(
                f"\nGemini customization attempt "
                f"{attempt}/{max_attempts}"
            )

            customized_text = customize_resume(
                candidate,
                job["description"]
            )

            output_path = save_customized_resume(
                customized_text,
                candidate["name"]
            )

            print(f"Customized resume saved: {output_path}")
            print("Original resume remains unchanged.")

            return customized_text

        except Exception as error:

            error_message = str(error)

            temporary_error = (
                "503" in error_message
                or "UNAVAILABLE" in error_message
                or "429" in error_message
                or "RESOURCE_EXHAUSTED" in error_message
            )

            if not temporary_error:
                raise

            if attempt < max_attempts:

                wait_time = 5 * (2 ** (attempt - 1))

                print(
                    f"Temporary Gemini error. "
                    f"Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

            else:
                print(
                    "Gemini remained unavailable after "
                    "all retry attempts."
                )

                raise



# =========================================================
# EMAIL DRAFT GENERATION
# =========================================================

def generate_recruiter_draft(
    candidate,
    recruiter,
    post,
    customized_resume
):
    """Generate and save one personalized email draft."""

    email_address = recruiter.get("email")

    if not email_address:
        print("Skipping: recruiter email is missing.")
        return None

    if not post.get("url"):
        print("Skipping: job post URL is missing.")
        return None

    job = build_job_information(post, candidate)

    recruiter_name = recruiter.get("name") or "Recruiter"

    expected_path = get_draft_path(
        candidate["name"],
        recruiter_name,
        post["url"]
    )

    if expected_path.exists():
        print(f"Duplicate draft skipped: {expected_path.name}")
        return None

    # Adapt the recruiter extractor's output to the email generator.
    email_recruiter = {
        "name": recruiter_name,
        "email": email_address,
        "location": recruiter.get("location", "Not specified")
    }

    print(f"\nGenerating draft for: {recruiter_name}")
    print(f"Recruiter email: {email_address}")

    generated_text = generate_email(
        candidate,
        email_recruiter,
        job,
        customized_resume
    )

    parsed_email = parse_generated_email(generated_text)

    email = {
        "to": email_address,
        "subject": parsed_email["subject"],
        "body": parsed_email["body"]
    }

    display_email(email)

    # Append a unique post identifier to avoid overwriting
    # drafts for different opportunities from the same recruiter.
    unique_recruiter_name = (
        f"{recruiter_name}_"
        f"{hashlib.sha256(post['url'].encode()).hexdigest()[:10]}"
    )

    output_path = save_email_draft(
        email,
        candidate["name"],
        unique_recruiter_name
    )

    print(f"\nDraft saved: {output_path}")

    return output_path


# =========================================================
# MAIN APPLICATION WORKFLOW
# =========================================================

def main():

    print("\n")
    print("=" * 60)
    print("       AI RECRUITMENT & OUTREACH AUTOMATION SYSTEM")
    print("=" * 60)

    # -----------------------------------------------------
    # STEP 1: Initialize database
    # -----------------------------------------------------

    print("\n[STEP 1] Initializing database...")

    initialize_database()

    # -----------------------------------------------------
    # STEP 2: Load candidate
    # -----------------------------------------------------

    print("\n[STEP 2] Loading candidate...")

    candidate_id = DEFAULT_CANDIDATE

    candidate_config = get_candidate(candidate_id)

    candidate = load_candidate_resume({
        **candidate_config,
        "candidate_id": candidate_id
    })

    # -----------------------------------------------------
    # STEP 3: Collect recruitment posts
    # -----------------------------------------------------

    print("\n[STEP 3] Collecting recruitment posts...")

    posts = collect_posts(POSTS_FILE)

    if not posts:
        print("No recruitment posts available.")
        return

    # -----------------------------------------------------
    # STEP 4: Filter opportunities
    # -----------------------------------------------------

    print("\n[STEP 4] Filtering recruitment opportunities...")

    filtered_posts = filter_posts(
        posts,
        candidate_id
    )

    print(f"Qualified opportunities: {len(filtered_posts)}")

    if not filtered_posts:
        print("No matching opportunities found.")
        return

    # -----------------------------------------------------
    # STEP 5: Extract recruiter information
    # -----------------------------------------------------

    print("\n[STEP 5] Extracting recruiter contacts...")

    recruiters = process_recruiter_contacts(filtered_posts)

    display_recruiters(recruiters)

    # -----------------------------------------------------
    # STEP 6: Save data in SQLite
    # -----------------------------------------------------

    print("\n[STEP 6] Saving recruitment data...")

    store_recruitment_data(
        filtered_posts,
        recruiters
    )

    # -----------------------------------------------------
    # STEP 7: Candidate-job matching
    # -----------------------------------------------------

    print("\n[STEP 7] Matching candidate with opportunities...")

    matched_opportunities = []

    for post in filtered_posts:

        print("\nEvaluating:", post.get("url", "Unknown URL"))

        try:
            result = evaluate_candidate(post, candidate)

            if result is None:
                continue

            if result["overall_score"] >= MINIMUM_MATCH_SCORE:

                matched_opportunities.append({
                    "post": post,
                    "match_result": result
                })

                print("Opportunity qualified for outreach.")

            else:
                print("Opportunity does not meet the match threshold.")

        except Exception as error:
            print(f"Matching error: {error}")

    print(
        f"\nOpportunities qualified for outreach: "
        f"{len(matched_opportunities)}"
    )

    if not matched_opportunities:
        print("No opportunities passed the candidate matching threshold.")
        display_database_summary()
        return

    # -----------------------------------------------------
    # STEP 8: Customize resume and generate email drafts
    # -----------------------------------------------------

    print("\n[STEP 8] Generating personalized email drafts...")

    generated_drafts = 0

    for opportunity in matched_opportunities:

        post = opportunity["post"]

        matching_recruiters = [
            recruiter
            for recruiter in recruiters
            if recruiter.get("post_url") == post.get("url")
        ]

        recruiters_with_emails = [
            recruiter
            for recruiter in matching_recruiters
            if recruiter.get("emails")
        ]

        if not recruiters_with_emails:
            print(
                "\nNo recruiter email found for:",
                post.get("url")
            )
            continue

        try:
            job = build_job_information(post, candidate)

            customized_resume = customize_candidate_resume(
                candidate,
                job
            )

            for recruiter in recruiters_with_emails:

                for email_address in recruiter["emails"]:

                    email_recruiter = {
                        **recruiter,
                        "email": email_address
                    }

                    try:
                        output_path = generate_recruiter_draft(
                            candidate,
                            email_recruiter,
                            post,
                            customized_resume
                        )

                        if output_path:
                            generated_drafts += 1

                    except Exception as error:
                        print(
                            f"Email generation error for "
                            f"{email_address}: {error}"
                        )

        except Exception as error:
            print(
                f"Resume customization error for "
                f"{post.get('url')}: {error}"
            )

    # -----------------------------------------------------
    # STEP 9: Display database summary
    # -----------------------------------------------------

    print("\n[STEP 9] Final database summary...")

    display_database_summary()

    # -----------------------------------------------------
    # FINAL SUMMARY
    # -----------------------------------------------------

    print("\n")
    print("=" * 60)
    print("             WORKFLOW COMPLETED")
    print("=" * 60)

    print(f"Collected posts: {len(posts)}")
    print(f"Qualified posts: {len(filtered_posts)}")
    print(f"Matched opportunities: {len(matched_opportunities)}")
    print(f"Email drafts generated: {generated_drafts}")

    print(f"\nDraft location: {DRAFT_DIR}")

    print("\nIMPORTANT:")
    print("No emails have been sent automatically.")
    print("Review each draft before sending manually.")

    print("=" * 60)


# =========================================================
# APPLICATION ENTRY POINT
# =========================================================

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\nApplication interrupted by user.")

    except Exception as error:
        print(f"\nApplication error: {error}")

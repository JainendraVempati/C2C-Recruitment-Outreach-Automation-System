
import re

from email_validator import (
    validate_email,
    EmailNotValidError
)

from config import DEFAULT_CANDIDATE
from linkedin_scraper import collect_posts
from job_filter import filter_posts


def extract_emails(text):
    """Find and validate email addresses in a post."""

    email_pattern = (
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    )

    found_emails = re.findall(email_pattern, text or "")

    valid_emails = []

    for email in found_emails:
        try:
            result = validate_email(
                email,
                check_deliverability=False
            )

            normalized_email = result.normalized.lower()

            if normalized_email not in valid_emails:
                valid_emails.append(normalized_email)

        except EmailNotValidError:
            continue

    return valid_emails


def extract_phone_numbers(text):
    """Find possible phone numbers in a post."""

    phone_pattern = (
        r"(?<!\w)(?:\+?1[\s.-]?)?"
        r"(?:\(?\d{3}\)?[\s.-]?)"
        r"\d{3}[\s.-]?\d{4}(?!\w)"
    )

    found_numbers = re.findall(phone_pattern, text or "")

    unique_numbers = []

    for number in found_numbers:

        cleaned_number = number.strip()

        if cleaned_number not in unique_numbers:
            unique_numbers.append(cleaned_number)

    return unique_numbers


def extract_recruiter_name(text, author=None):
    """Extract a recruiter name using available post information."""

    if author and author.strip():
        return author.strip()

    patterns = [
        r"contact\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        r"reach\s+out\s+to\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        r"ask\s+for\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)"
    ]

    for pattern in patterns:

        match = re.search(pattern, text or "", re.IGNORECASE)

        if match:
            return match.group(1).strip()

    return "Unknown"


def extract_recruiter_details(post):
    """Extract contact information from one recruitment post."""

    text = post.get("text", "")

    recruiter = {
        "name": extract_recruiter_name(
            text,
            post.get("author")
        ),

        "emails": extract_emails(text),

        "phone_numbers": extract_phone_numbers(text),

        "location": post.get("location", "Unknown"),

        "job_type": post.get("job_type", "Unknown"),

        "post_url": post.get("url", "Not available"),

        "candidate_id": post.get(
            "candidate_id",
            DEFAULT_CANDIDATE
        )
    }

    return recruiter


def process_recruiter_contacts(posts):
    """Extract recruiter details from all filtered posts."""

    recruiters = []

    for post in posts:

        recruiter = extract_recruiter_details(post)

        recruiters.append(recruiter)

    return recruiters


def display_recruiters(recruiters):
    """Display extracted recruiter information."""

    print("\n========== RECRUITER CONTACT DETAILS ==========")

    if not recruiters:
        print("No recruiter contacts found.")
        return

    for index, recruiter in enumerate(recruiters, start=1):

        print(f"\nRecruiter {index}")
        print("-" * 45)

        print(f"Name: {recruiter['name']}")
        print(f"Emails: {recruiter['emails']}")
        print(f"Phone Numbers: {recruiter['phone_numbers']}")
        print(f"Location: {recruiter['location']}")
        print(f"Job Type: {recruiter['job_type']}")
        print(f"Post URL: {recruiter['post_url']}")

    print("\nTotal recruiters extracted:", len(recruiters))


if __name__ == "__main__":

    try:
        posts = collect_posts("data/sample_posts.json")

        filtered_posts = filter_posts(
            posts,
            DEFAULT_CANDIDATE
        )

        recruiters = process_recruiter_contacts(
            filtered_posts
        )

        display_recruiters(recruiters)

    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}")

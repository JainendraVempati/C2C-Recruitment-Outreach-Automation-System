
import re
from datetime import datetime, timezone
from datetime import timedelta

from config import (
    POST_AGE_HOURS,
    SEARCH_KEYWORDS,
    EXCLUSION_KEYWORDS,
    US_LOCATIONS,
    DEFAULT_CANDIDATE,
)

from candidate_manager import get_candidate
from linkedin_scraper import collect_posts


def parse_posted_date(posted_at):
    """Convert an ISO date string into a timezone-aware datetime."""

    if not posted_at:
        return None

    try:
        date = datetime.fromisoformat(
            posted_at.replace("Z", "+00:00")
        )

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        return date.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


def is_recent_post(post):
    """Check whether a post was published within the configured time."""

    posted_date = parse_posted_date(post.get("posted_at"))

    if posted_date is None:
        return False

    current_time = datetime.now(timezone.utc)
    age = current_time - posted_date

    return timedelta(0) <= age <= timedelta(hours=POST_AGE_HOURS)


def timedelta_check(age):
    """Check whether the post age is within the allowed time window."""

    from datetime import timedelta

    return timedelta(0) <= age <= __import__(
        "datetime"
    ).timedelta(hours=POST_AGE_HOURS)


def normalize_text(text):
    """Normalize text for more reliable keyword matching."""

    text = str(text).lower()

    text = re.sub(r"\bdevelopers\b", "developer", text)
    text = re.sub(r"\bengineers\b", "engineer", text)

    return text


def contains_search_keyword(post):
    """Check whether a post contains relevant search keywords."""

    content = normalize_text(post.get("text", ""))

    return any(
        normalize_text(keyword) in content
        for keyword in SEARCH_KEYWORDS
    )


def is_us_based(post):
    """Check whether a recruitment post is based in the USA."""

    location = str(post.get("location", ""))
    content = str(post.get("text", ""))

    combined_text = f"{location} {content}".lower()

    for place in US_LOCATIONS:

        place = place.lower()

        if place == "us":
            pattern = r"\bus\b"
        elif place == "usa":
            pattern = r"\busa\b"
        else:
            pattern = r"\b" + re.escape(place) + r"\b"

        if re.search(pattern, combined_text):
            return True

    return False


def is_excluded_post(post):
    """Identify bench-marketing and other excluded posts."""

    content = normalize_text(post.get("text", ""))

    return any(
        normalize_text(keyword) in content
        for keyword in EXCLUSION_KEYWORDS
    )


def matches_candidate_role(post, candidate):
    """Check whether a post matches the candidate's target roles."""

    content = normalize_text(post.get("text", ""))

    return any(
        normalize_text(role) in content
        for role in candidate.get("target_roles", [])
    )


def classify_job_type(post):
    """Identify the employment type mentioned in a post."""

    content = str(post.get("text", "")).lower()

    if re.search(r"\bc2c\b", content):
        return "C2C"

    if re.search(r"\bw-?2\b", content):
        return "W2"

    if "full-time" in content or "full time" in content:
        return "Full-Time"

    return "Unknown"


def filter_posts(posts, candidate_id=DEFAULT_CANDIDATE):
    """Apply all recruitment filters for a specific candidate."""

    candidate = get_candidate(candidate_id)

    filtered_posts = []

    for post in posts:

        if not is_recent_post(post):
            continue

        if not is_us_based(post):
            continue

        if is_excluded_post(post):
            continue

        if not contains_search_keyword(post):
            continue

        if not matches_candidate_role(post, candidate):
            continue

        # Add the classified job type to the result.
        result = post.copy()
        result["job_type"] = classify_job_type(post)
        result["candidate_id"] = candidate_id

        filtered_posts.append(result)

    return filtered_posts


def display_filtered_posts(posts):
    """Display all qualified recruitment opportunities."""

    print("\nFILTERED RECRUITMENT OPPORTUNITIES")
    print("=" * 55)

    if not posts:
        print("No matching opportunities found.")
        return

    for index, post in enumerate(posts, start=1):

        print(f"\nPOST {index}")
        print("-" * 55)

        print(f"Author: {post.get('author', 'Unknown')}")
        print(f"Content: {post.get('text', 'No content')}")
        print(f"Location: {post.get('location', 'Unknown')}")
        print(f"Job Type: {post.get('job_type', 'Unknown')}")
        print(f"URL: {post.get('url', 'Not available')}")

    print("\n" + "=" * 55)
    print(f"Total matching opportunities: {len(posts)}")


if __name__ == "__main__":

    try:
        candidate_id = DEFAULT_CANDIDATE

        candidate = get_candidate(candidate_id)

        print(f"\nFiltering jobs for: {candidate['name']}")
        print(f"Target roles: {', '.join(candidate['target_roles'])}")

        posts = collect_posts("data/sample_posts.json")

        filtered_posts = filter_posts(posts, candidate_id)

        display_filtered_posts(filtered_posts)

    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}")

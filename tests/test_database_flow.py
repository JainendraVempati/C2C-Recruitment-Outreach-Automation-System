
import sys
from pathlib import Path

# Get the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Add project root to Python import path
sys.path.insert(0, str(PROJECT_ROOT))

from config import DEFAULT_CANDIDATE

from linkedin_scraper import collect_posts
from job_filter import filter_posts

from recruiter_extractor import process_recruiter_contacts

from database_manager import (
    initialize_database,
    save_job_post,
    save_recruiter,
    link_recruiter_to_post,
    display_database_summary
)


# Locate sample recruitment data
sample_file = PROJECT_ROOT / "data" / "sample_posts.json"


def main():

    # Stage 6: Initialize database
    initialize_database()

    # Stage 3: Collect recruitment posts
    posts = collect_posts(sample_file)

    # Stage 4: Filter relevant opportunities
    filtered_posts = filter_posts(
        posts,
        DEFAULT_CANDIDATE
    )

    print(f"\nQualified posts: {len(filtered_posts)}")

    # Save qualified job posts
    post_ids = {}

    for post in filtered_posts:

        post_id = save_job_post(post)

        post_ids[post["url"]] = post_id

    # Stage 5: Extract recruiter information
    recruiters = process_recruiter_contacts(filtered_posts)

    # Stage 6: Save recruiters and connect them to posts
    for post, recruiter in zip(filtered_posts, recruiters):

        recruiter_ids = save_recruiter(recruiter)

        for recruiter_id in recruiter_ids:

            link_recruiter_to_post(
                recruiter_id,
                post_ids[post["url"]]
            )

    # Display database summary
    display_database_summary()


if __name__ == "__main__":
    main()

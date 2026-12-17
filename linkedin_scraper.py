
import json
import csv
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def load_posts_from_json(file_path):
    """Load recruitment posts from a JSON file."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Recruitment data file not found: {path}"
        )

    with open(path, "r", encoding="utf-8") as file:
        posts = json.load(file)

    if not isinstance(posts, list):
        raise ValueError("JSON must contain a list of posts.")

    return posts


def load_posts_from_csv(file_path):
    """Load recruitment posts from a CSV file."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Recruitment data file not found: {path}"
        )

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        posts = list(reader)

    return posts


def collect_posts(file_path):
    """Collect recruitment posts from an authorized data export."""

    path = Path(file_path)

    if path.suffix.lower() == ".json":
        posts = load_posts_from_json(path)

    elif path.suffix.lower() == ".csv":
        posts = load_posts_from_csv(path)

    else:
        raise ValueError("Only JSON and CSV files are supported.")

    print(f"\nSuccessfully collected {len(posts)} posts.")

    return posts


def display_posts(posts):
    """Display collected recruitment posts."""

    print("\n" + "=" * 50)

    for index, post in enumerate(posts, start=1):

        print(f"\nPOST {index}")
        print("-" * 50)

        print(f"Author: {post.get('author', 'Unknown')}")
        print(f"Content: {post.get('text', 'No content')}")
        print(f"Location: {post.get('location', 'Unknown')}")
        print(f"Posted At: {post.get('posted_at', 'Unknown')}")
        print(f"URL: {post.get('url', 'Not available')}")

    print("\n" + "=" * 50)


if __name__ == "__main__":

    sample_file = DATA_DIR / "sample_posts.json"

    try:
        posts = collect_posts(sample_file)
        display_posts(posts)

    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: {error}")

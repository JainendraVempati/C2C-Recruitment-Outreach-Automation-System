
from pathlib import Path
from config import CLIENTS_DIR


# Store all candidate profiles
CANDIDATES = {
    "demo_candidate": {
        "name": "Demo Candidate",
        "email": "demo@example.com",
        "phone": "",

        "target_roles": [
            "Java Developer"
        ],

        "skills": [
            "Python",
            "Java",
            "SQL",
            "Spring Boot"
        ],

        "resume_path": CLIENTS_DIR / "demo_resume.docx"
    }
}


def get_all_candidates():
    """Return all configured candidates."""
    return CANDIDATES


def get_candidate(candidate_id):
    """Retrieve a candidate using their ID."""

    candidate = CANDIDATES.get(candidate_id)

    if not candidate:
        raise ValueError(
            f"Candidate '{candidate_id}' not found."
        )

    return candidate


def display_candidates():
    """Display all available candidates."""

    print("\nAVAILABLE CANDIDATES")
    print("-" * 40)

    for candidate_id, candidate in CANDIDATES.items():

        print(f"ID: {candidate_id}")
        print(f"Name: {candidate['name']}")

        print(
            f"Target Roles: "
            f"{', '.join(candidate['target_roles'])}"
        )

        print("-" * 40)


# Execute this section when the file is run directly
if __name__ == "__main__":
    display_candidates()


import re

from pathlib import Path
from pypdf import PdfReader
from docx import Document

from config import CLIENTS_DIR


# Skills we want to identify
KNOWN_SKILLS = [
    "Python", "Java", "JavaScript", "C++",
    "SQL", "Machine Learning", "Deep Learning",
    "Artificial Intelligence", "TensorFlow",
    "PyTorch", "Scikit-learn", "Pandas",
    "NumPy", "React", "Node.js", "Spring Boot",
    "AWS", "Azure", "Docker", "Kubernetes",
    "Git", "MongoDB", "FastAPI", "Flask"
]


def extract_text(file_path):
    """Extract text from PDF or DOCX files."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Resume not found: {file_path}")

    # Extract text from PDF
    if file_path.suffix.lower() == ".pdf":

        reader = PdfReader(file_path)

        text = ""

        for page in reader.pages:
            text += page.extract_text() or ""

        return text

    # Extract text from DOCX
    elif file_path.suffix.lower() == ".docx":

        document = Document(file_path)

        text = "\n".join(
            paragraph.text for paragraph in document.paragraphs
        )

        return text

    else:
        raise ValueError("Only PDF and DOCX files are supported.")


def extract_email(text):
    """Extract email address."""

    emails = re.findall(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )

    return emails[0] if emails else "Not found"


def extract_phone(text):
    """Extract a possible phone number."""

    phones = re.findall(
        r"\+?\d[\d\s().-]{7,}\d",
        text
    )

    return phones[0].strip() if phones else "Not found"


def extract_skills(text):
    """Identify known skills in resume text."""

    found_skills = []

    for skill in KNOWN_SKILLS:

        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"

        if re.search(pattern, text, re.IGNORECASE):
            found_skills.append(skill)

    return found_skills


def parse_resume(file_path):
    """Extract candidate information from a resume."""

    text = extract_text(file_path)

    profile = {
        "name": Path(file_path).stem,
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "resume_text": text
    }

    return profile


def display_profile(profile):

    print("\n========== CANDIDATE PROFILE ==========")

    print(f"Name: {profile['name']}")
    print(f"Email: {profile['email']}")
    print(f"Phone: {profile['phone']}")

    print(
        "Skills:",
        ", ".join(profile["skills"]) if profile["skills"]
        else "No skills found"
    )

    print("\nResume Text Preview:")
    print(profile["resume_text"][:500])


if __name__ == "__main__":

    resume_file = CLIENTS_DIR / "demo_resume.pdf"

    try:
        candidate = parse_resume(resume_file)
        display_profile(candidate)

    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}")


import re
from pathlib import Path

from docx import Document

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import GEMINI_API_KEY, GEMINI_MODEL, CLIENTS_DIR
from resume_parser import parse_resume


# Store generated email drafts separately.
BASE_DIR = Path(__file__).resolve().parent
DRAFT_DIR = BASE_DIR / "email_drafts"
DRAFT_DIR.mkdir(parents=True, exist_ok=True)

# Stage 9 output directory.
RESUME_OUTPUT_DIR = BASE_DIR / "generated_resumes"


def configure_gemini():
    """Initialize Gemini through LangChain."""

    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing in .env")

    if not GEMINI_MODEL:
        raise ValueError("GEMINI_MODEL is missing in .env")

    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GEMINI_API_KEY,
        max_retries=1,
        timeout=60
    )


def extract_customized_resume(file_path):
    """Extract text from the customized DOCX resume."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Customized resume not found: {file_path}"
        )

    document = Document(file_path)

    paragraphs = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs)


def build_email_prompt(candidate, recruiter, job):
    """Build a personalized recruiter outreach prompt."""

    template = """
You are a professional recruitment outreach assistant.

Write a concise, professional and personalized email introducing
a candidate to a recruiter for a specific job opportunity.

CANDIDATE INFORMATION:

Name:
{candidate_name}

Skills extracted from the original resume:
{candidate_skills}

Original resume:
{original_resume}

Customized resume:
{customized_resume}

RECRUITER INFORMATION:

Recruiter name:
{recruiter_name}

Recruiter email:
{recruiter_email}

Recruiter location:
{recruiter_location}

JOB INFORMATION:

Job title:
{job_title}

Job type:
{job_type}

Job location:
{job_location}

Job description:
{job_description}

STRICT FACTUAL RULES:

1. Use only information supported by the original resume.
2. The original resume is the source of truth.
3. The customized resume is provided only to help prioritize
   relevant existing information.
4. Never invent candidate skills, experience, qualifications,
   projects, achievements or employment history.
5. Never invent years of experience.
6. Never claim a candidate has professional experience unless
   the original resume explicitly supports that claim.
7. Do not invent a candidate's availability, work authorization,
   visa status or willingness to relocate.
8. Do not claim that the candidate is a perfect match.
9. Mention only skills relevant to this job that are supported
   by the original resume.
10. Do not invent a recruiter name. If unavailable, use
    "Hello" as the greeting.

EMAIL WRITING INSTRUCTIONS:

- Keep the email professional and concise.
- Personalize the greeting using the recruiter's name when available.
- Mention the actual job title and location when available.
- Introduce the candidate briefly.
- Highlight relevant verified technical skills.
- Ask whether the recruiter would be interested in reviewing
  the candidate's resume.
- Do not include unnecessary personal information.
- Do not include fake contact details.
- Do not claim an attachment has been sent. This is only a draft.
- Use "Best regards" as the closing.
- Do not add explanations outside the email.

OUTPUT FORMAT:

SUBJECT: [Professional email subject]

BODY:
[Complete email body]

Return only this format.
"""

    return PromptTemplate(
        input_variables=[
            "candidate_name",
            "candidate_skills",
            "original_resume",
            "customized_resume",
            "recruiter_name",
            "recruiter_email",
            "recruiter_location",
            "job_title",
            "job_type",
            "job_location",
            "job_description"
        ],
        template=template
    )


def generate_email(candidate, recruiter, job, customized_resume):
    """Generate a recruiter outreach email using Gemini."""

    if not recruiter.get("email"):
        raise ValueError("Recruiter email address is missing.")

    llm = configure_gemini()
    prompt = build_email_prompt(candidate, recruiter, job)

    chain = prompt | llm | StrOutputParser()

    print("\nGenerating personalized recruiter email...")
    print("Sending information to Gemini. Please wait...\n")

    response = chain.invoke({
        "candidate_name": candidate.get("name", "Candidate"),
        "candidate_skills": ", ".join(candidate.get("skills", [])),
        "original_resume": candidate.get("resume_text", ""),
        "customized_resume": customized_resume,
        "recruiter_name": recruiter.get("name") or "Not provided",
        "recruiter_email": recruiter.get("email"),
        "recruiter_location": recruiter.get("location") or "Not provided",
        "job_title": job.get("title") or "Not specified",
        "job_type": job.get("job_type") or "Not specified",
        "job_location": job.get("location") or "Not specified",
        "job_description": job.get("description", "")
    })

    if not response or not response.strip():
        raise ValueError("Gemini returned an empty email.")

    return response.strip()


def parse_generated_email(generated_text):
    """Separate the generated email subject and body."""

    subject_match = re.search(
        r"SUBJECT:\s*(.+)",
        generated_text,
        re.IGNORECASE
    )

    body_match = re.search(
        r"BODY:\s*([\s\S]+)",
        generated_text,
        re.IGNORECASE
    )

    if not subject_match or not body_match:
        raise ValueError(
            "Could not identify the subject and body in Gemini's response."
        )

    subject = subject_match.group(1).strip()
    body = body_match.group(1).strip()

    if not subject or not body:
        raise ValueError("Generated email subject or body is empty.")

    return {
        "subject": subject,
        "body": body
    }


def save_email_draft(email, candidate_name, recruiter_name):
    """Save the generated email as a text draft."""

    def safe_filename(value):
        value = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value))
        return value.strip("_") or "Unknown"

    filename = (
        f"{safe_filename(candidate_name)}_"
        f"{safe_filename(recruiter_name)}.txt"
    )

    output_path = DRAFT_DIR / filename

    with open(output_path, "w", encoding="utf-8") as file:
        file.write(f"To: {email['to']}\n")
        file.write(f"Subject: {email['subject']}\n\n")
        file.write(email["body"])
        file.write("\n")

    return output_path


def display_email(email):
    """Display the generated email draft."""

    print("\n========== OUTREACH EMAIL DRAFT ==========\n")

    print(f"To: {email['to']}")
    print(f"Subject: {email['subject']}")

    print("\nBody:\n")
    print(email["body"])

    print("\n==========================================")


def main():
    """Run the complete email generation workflow."""

    print("\n========== EMAIL GENERATOR ==========\n")

    # Stage 7: Parse the original candidate resume.
    resume_file = CLIENTS_DIR / "demo_resume.pdf"

    if not resume_file.exists():
        raise FileNotFoundError(
            f"Original resume not found: {resume_file}"
        )

    candidate = parse_resume(resume_file)

    print("Original candidate resume loaded.")

    # Stage 9: Load the customized resume.
    customized_resume_file = (
        RESUME_OUTPUT_DIR / "demo_resume_customized.docx"
    )

    customized_resume = extract_customized_resume(
        customized_resume_file
    )

    print("Customized resume loaded.")

    # Demo recruiter information.
    # Later, these values will come from Stage 5 and SQLite.
    recruiter = {
        "name": "John Smith",
        "email": "john@example.com",
        "location": "Dallas, USA"
    }

    # Demo job information.
    # Later, this information will come from Stage 4 and SQLite.
    job = {
        "title": "Java Developer",
        "job_type": "C2C",
        "location": "Dallas, USA",
        "description": """
        We are looking for a Java Developer.

        Required skills:
        - Java
        - Spring Boot
        - SQL

        The candidate should have knowledge of backend development
        and REST APIs.
        """
    }

    print("Recruiter information loaded.")
    print("Job information loaded.")

    # Generate email using LangChain and Gemini.
    generated_text = generate_email(
        candidate,
        recruiter,
        job,
        customized_resume
    )

    # Parse the generated subject and body.
    parsed_email = parse_generated_email(generated_text)

    # Add recipient address.
    email = {
        "to": recruiter["email"],
        "subject": parsed_email["subject"],
        "body": parsed_email["body"]
    }

    # Display draft.
    display_email(email)

    # Save draft.
    output_path = save_email_draft(
        email,
        candidate.get("name", "Candidate"),
        recruiter.get("name", "Recruiter")
    )

    print(f"\nDraft saved at: {output_path}")
    print("\nNo email has been sent. This is a draft only.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError: {error}")

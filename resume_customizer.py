
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import GEMINI_API_KEY, GEMINI_MODEL, CLIENTS_DIR
from resume_parser import parse_resume


# Store customized resumes separately.
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "generated_resumes"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def configure_gemini():
    """Initialize the Gemini model through LangChain."""

    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is missing. Add it to your .env file."
        )

    if not GEMINI_MODEL:
        raise ValueError(
            "GEMINI_MODEL is missing. Add an available Gemini model ID "
            "to your .env file."
        )

    llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    google_api_key=GEMINI_API_KEY,
    max_retries=1,
    timeout=60
)

    return llm


def build_prompt():
    """Create the resume customization prompt."""

    template = """
You are an expert technical resume editor.

Your task is to customize the candidate's original resume
according to the provided job description.

STRICT FACTUAL RULES:

1. Use only information supported by the original resume.
2. Never invent skills, qualifications, certifications, degrees,
   employers, job titles, projects, or responsibilities.
3. Never invent employment dates or years of experience.
4. Never invent achievements, percentages, or numerical metrics.
5. Never claim professional experience with a technology
   unless the original resume supports that claim.
6. Do not turn theoretical knowledge into professional experience.
7. Do not add skills just because the job description requests them.
8. Do not change the meaning of the candidate's experience.
9. Correct grammar and improve clarity without changing facts.
10. If information is missing, leave it out rather than guessing.

CUSTOMIZATION INSTRUCTIONS:

- Prioritize skills relevant to the job description.
- Highlight relevant existing projects and experience.
- Reorganize sections to improve relevance.
- Use professional, concise language.
- Use ATS-friendly headings and bullet points.
- Preserve factual education and employment information.
- Do not include explanations or commentary.

Use the following headings where supported by the original resume:

PROFESSIONAL SUMMARY
TECHNICAL SKILLS
WORK EXPERIENCE
PROJECTS
EDUCATION
CERTIFICATIONS

Do not create empty sections.

ORIGINAL RESUME:
{resume_text}

JOB DESCRIPTION:
{job_description}

Return only the customized resume content.
"""

    return PromptTemplate(
        input_variables=["resume_text", "job_description"],
        template=template
    )


def customize_resume(candidate, job_description):
    """Generate a customized resume using a LangChain pipeline."""

    llm = configure_gemini()
    prompt = build_prompt()

    # LangChain Expression Language pipeline.
    chain = prompt | llm | StrOutputParser()

    print("\nSending resume and job description to Gemini...")
    print("Generating customized resume. Please wait...\n")

    customized_text = chain.invoke({
        "resume_text": candidate.get("resume_text", ""),
        "job_description": job_description
    })

    if not customized_text or not customized_text.strip():
        raise ValueError("Gemini returned an empty response.")

    return customized_text.strip()


def create_output_filename(candidate_name):
    """Generate a safe output filename."""

    safe_name = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        candidate_name.strip()
    ).strip("_")

    if not safe_name:
        safe_name = "Candidate"

    return OUTPUT_DIR / f"{safe_name}_customized.docx"


def save_customized_resume(customized_text, candidate_name):
    """Save the customized resume as a DOCX document."""

    output_path = create_output_filename(candidate_name)

    document = Document()

    # Set default document font.
    normal_style = document.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10)

    headings = {
        "PROFESSIONAL SUMMARY",
        "SUMMARY",
        "TECHNICAL SKILLS",
        "SKILLS",
        "WORK EXPERIENCE",
        "EXPERIENCE",
        "PROJECTS",
        "EDUCATION",
        "CERTIFICATIONS"
    }

    for line in customized_text.splitlines():
        line = line.strip()

        if not line:
            continue

        clean_line = line.strip("#* ").upper()

        if clean_line in headings:
            document.add_heading(clean_line, level=1)

        elif line.startswith(("- ", "* ", "• ")):
            document.add_paragraph(
                line[2:].strip(),
                style="List Bullet"
            )

        else:
            document.add_paragraph(line)

    document.save(output_path)

    return output_path


def get_job_description():
    """Collect a multiline job description from the user."""

    print("\nPaste the complete job description below.")
    print("Type END on a separate line when finished.\n")

    lines = []

    while True:
        line = input()

        if line.strip().upper() == "END":
            break

        lines.append(line)

    job_description = "\n".join(lines).strip()

    if not job_description:
        raise ValueError("Job description cannot be empty.")

    return job_description


def main():
    """Execute the complete resume customization workflow."""

    print("\n========== RESUME CUSTOMIZER ==========\n")

    # Load original resume.
    resume_file = CLIENTS_DIR / "demo_resume.pdf"

    if not resume_file.exists():
        raise FileNotFoundError(
            f"Resume not found: {resume_file}"
        )

    print(f"Reading resume: {resume_file.name}")

    candidate = parse_resume(resume_file)

    candidate_name = candidate.get("name", "Candidate")

    if not candidate.get("resume_text", "").strip():
        raise ValueError("No text could be extracted from the resume.")

    print("Resume successfully parsed.")
    print(f"Candidate: {candidate_name}")

    # Get job description.
    job_description = get_job_description()

    # Generate customized resume.
    customized_text = customize_resume(
        candidate,
        job_description
    )

    # Save generated DOCX.
    output_path = save_customized_resume(
        customized_text,
        candidate_name
    )

    print(f"Candidate: {candidate_name}")
    print(f"Generated file: {output_path}")
    print("Original resume was not modified.")
    print("Review all generated claims against the original resume.")



if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError: {error}")


from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent

DATABASE_PATH = BASE_DIR / "recruiters.db"

# Directory for candidate resumes
CLIENTS_DIR = BASE_DIR / "clients"

# Create clients directory if it doesn't exist
CLIENTS_DIR.mkdir(parents=True, exist_ok=True)


# Candidate configuration
DEFAULT_CANDIDATE = "demo_candidate"

SUPPORTED_COUNTRIES = [
    "United States",
    "USA",
    "US"
]

SUPPORTED_JOB_TYPES = [
    "C2C",
    "W2",
    "Full-Time"
]





# Stage 4: Job filtering configuration

# Consider posts published within the last 24 hours
POST_AGE_HOURS = 24

# Keywords used to identify relevant opportunities
SEARCH_KEYWORDS = [
    "Java Developer",
    "Java",
    "Spring Boot",
    "Backend Developer"
]

# Posts containing these terms will be excluded
EXCLUSION_KEYWORDS = [
    "bench sales",
    "bench marketing",
    "bench recruiter",
    "marketing candidates",
    "candidate marketing"
]

# Supported US locations
US_LOCATIONS = [
    "United States",
    "USA",
    "US",
    "Texas",
    "California",
    "New York",
    "Dallas",
    "Houston",
    "Austin",
    "Chicago",
    "New Jersey",
    "Florida",
    "Washington",
    "Massachusetts",
    "Georgia"
]



import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "")







import os
from dotenv import load_dotenv

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

TEST_MODE = os.getenv("TEST_MODE", "true").lower() == "true"
TEST_EMAIL = os.getenv("TEST_EMAIL", "")

DATABASE_PATH = BASE_DIR / "recruiters.db"
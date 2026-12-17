
import sys
from pathlib import Path

# Add project root to Python import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import smtplib

from config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD


try:
    print("Connecting to Gmail...")

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=30
    ) as server:

        print("SMTP connection successful.")

        server.login(
            GMAIL_ADDRESS,
            GMAIL_APP_PASSWORD.replace(" ", "")
        )

        print("Gmail authentication successful.")

except Exception as error:
    print("Authentication failed:", repr(error))


import re
import sqlite3
import smtplib

from pathlib import Path
from email.message import EmailMessage

from config import (
    GMAIL_ADDRESS,
    GMAIL_APP_PASSWORD,
    TEST_MODE,
    TEST_EMAIL,
    DATABASE_PATH
)

BASE_DIR = Path(__file__).resolve().parent

# Stage 10 email draft.
DRAFT_FILE = BASE_DIR / "email_drafts" / "demo_resume_John_Smith.txt"

# Stage 9 customized resume.
RESUME_FILE = BASE_DIR / "generated_resumes" / "demo_resume_customized.docx"

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465


def initialize_email_log():
    """Create a table to track email activity."""

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS email_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                attachment TEXT,
                status TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(recipient, subject)
            )
        """)

        connection.commit()

    finally:
        connection.close()


def load_email_draft(file_path):
    """Read recipient, subject and body from the Stage 10 draft."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Email draft not found: {file_path}"
        )

    content = file_path.read_text(encoding="utf-8")

    to_match = re.search(
        r"^To:\s*(.+)$",
        content,
        re.MULTILINE
    )

    subject_match = re.search(
        r"^Subject:\s*(.+)$",
        content,
        re.MULTILINE
    )

    if not to_match or not subject_match:
        raise ValueError(
            "Email draft must contain To: and Subject: fields."
        )

    body_start = subject_match.end()

    body = content[body_start:].strip()

    recipient = to_match.group(1).strip()
    subject = subject_match.group(1).strip()

    if not body:
        raise ValueError("Email body is empty.")

    return {
        "recipient": recipient,
        "subject": subject,
        "body": body
    }


def validate_email_address(email):
    """Perform basic email address validation."""

    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    if not re.match(pattern, email):
        raise ValueError(f"Invalid email address: {email}")


def build_email_message(email_data, recipient):
    """Create an email message with the customized resume attached."""

    message = EmailMessage()

    message["From"] = GMAIL_ADDRESS
    message["To"] = recipient
    message["Subject"] = email_data["subject"]

    message.set_content(email_data["body"])

    if not RESUME_FILE.exists():
        raise FileNotFoundError(
            f"Customized resume not found: {RESUME_FILE}"
        )

    with open(RESUME_FILE, "rb") as attachment:
        file_data = attachment.read()

    message.add_attachment(
        file_data,
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=RESUME_FILE.name
    )

    return message


def check_duplicate_email(recipient, subject):
    """Prevent sending an already successfully sent email."""

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, status
            FROM email_logs
            WHERE recipient = ? AND subject = ?
        """, (recipient, subject))

        return cursor.fetchone()

    finally:
        connection.close()


def record_email_activity(recipient, subject, attachment, status):
    """Insert or update email activity in SQLite."""

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, status
            FROM email_logs
            WHERE recipient = ? AND subject = ?
        """, (recipient, subject))

        existing = cursor.fetchone()

        if existing:
            record_id, previous_status = existing

            if previous_status == "SENT":
                raise ValueError(
                    "This email has already been sent successfully."
                )

            cursor.execute("""
                UPDATE email_logs
                SET attachment = ?,
                    status = ?,
                    created_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (attachment, status, record_id))

        else:
            cursor.execute("""
                INSERT INTO email_logs (
                    recipient,
                    subject,
                    attachment,
                    status
                )
                VALUES (?, ?, ?, ?)
            """, (recipient, subject, attachment, status))

        connection.commit()

    finally:
        connection.close()


def display_email_preview(email_data, actual_recipient, sending_recipient):
    """Display the email before sending."""

    print("\n========== EMAIL PREVIEW ==========\n")

    print(f"To: {sending_recipient}")

    if TEST_MODE:
        print(f"Original recipient: {actual_recipient}")

    print(f"Subject: {email_data['subject']}")

    print("\nBody:\n")
    print(email_data["body"])

    print(f"\nAttachment: {RESUME_FILE}")
    print("\n===================================")


def send_email(message):
    """Send an email using Gmail SMTP SSL."""

    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        raise ValueError(
            "Gmail credentials are missing. Check your .env file."
        )

    with smtplib.SMTP_SSL(
        SMTP_SERVER,
        SMTP_PORT,
        timeout=30
    ) as server:

        server.login(
            GMAIL_ADDRESS,
            GMAIL_APP_PASSWORD.replace(" ", "")
        )

        server.send_message(message)


def main():
    """Execute the Gmail sending workflow."""

    print("\n========== GMAIL SENDER ==========\n")

    initialize_email_log()

    if not GMAIL_ADDRESS:
        raise ValueError("GMAIL_ADDRESS is missing in .env")

    # Load Stage 10 email draft.
    email_data = load_email_draft(DRAFT_FILE)

    original_recipient = email_data["recipient"]

    validate_email_address(original_recipient)

    # Check whether this email was already sent.
    existing = check_duplicate_email(
        original_recipient,
        email_data["subject"]
    )

    if existing and existing[1] == "SENT":
        raise ValueError(
            "This email has already been sent successfully. "
            "Duplicate sending blocked."
        )

    # Test mode sends only to the configured test address.
    if TEST_MODE:

        if not TEST_EMAIL:
            raise ValueError(
                "TEST_EMAIL is missing. Add your own email address "
                "to .env before running test mode."
            )

        validate_email_address(TEST_EMAIL)

        sending_recipient = TEST_EMAIL

    else:
        sending_recipient = original_recipient

        if not GMAIL_APP_PASSWORD:
            raise ValueError("GMAIL_APP_PASSWORD is missing in .env")

    # Build message with the customized resume.
    message = build_email_message(
        email_data,
        sending_recipient
    )

    # Preview before any sending operation.
    display_email_preview(
        email_data,
        original_recipient,
        sending_recipient
    )

    # Test mode: never sends an email.
    if TEST_MODE:

        record_email_activity(
            original_recipient,
            email_data["subject"],
            str(RESUME_FILE),
            "TESTED"
        )

        print("\nTEST MODE ENABLED")
        print(f"Original recipient: {original_recipient}")
        print(f"Test recipient: {TEST_EMAIL}")
        print("\nTest completed. No email was sent.")
        print("Email status: TESTED")

        return

    # Real sending requires explicit approval.
    print("\nWARNING: TEST MODE IS DISABLED.")
    print(f"Actual recipient: {original_recipient}")

    approval = input(
        "\nType SEND to approve sending this email: "
    ).strip()

    if approval != "SEND":
        print("\nSending cancelled.")
        print("No email was sent.")
        return

    # Send through Gmail SMTP.
    send_email(message)

    # Record only after successful sending.
    record_email_activity(
        original_recipient,
        email_data["subject"],
        str(RESUME_FILE),
        "SENT"
    )

    print("\nEmail successfully sent.")
    print(f"Recipient: {original_recipient}")
    print("Email status: SENT")


if __name__ == "__main__":
    try:
        main()

    except Exception as error:
        print(f"\nError: {error}")

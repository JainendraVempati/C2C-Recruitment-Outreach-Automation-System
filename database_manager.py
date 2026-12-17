
import sqlite3

from config import DATABASE_PATH


def get_connection():
    """Create a connection to the SQLite database."""

    connection = sqlite3.connect(DATABASE_PATH)

    # Return rows as dictionary-like objects.
    connection.row_factory = sqlite3.Row

    # Enforce foreign key relationships.
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create all required database tables."""

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Table 1: Store recruitment posts.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS job_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_url TEXT UNIQUE NOT NULL,
                author TEXT,
                post_text TEXT,
                location TEXT,
                job_type TEXT,
                posted_at TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 2: Store recruiter information.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS recruiters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                email TEXT,
                phone TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table 3: Connect recruiters with job posts.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS recruiter_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recruiter_id INTEGER NOT NULL,
                job_post_id INTEGER NOT NULL,

                FOREIGN KEY (recruiter_id)
                    REFERENCES recruiters(id),

                FOREIGN KEY (job_post_id)
                    REFERENCES job_posts(id),

                UNIQUE(recruiter_id, job_post_id)
            )
        """)

        # Prevent duplicate recruiter records by email.
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            unique_recruiter_email
            ON recruiters(email)
            WHERE email IS NOT NULL AND email != ''
        """)

        connection.commit()

        print("Database initialized successfully.")

    finally:
        connection.close()


def save_job_post(post):
    """Save a qualified job post and prevent duplicates."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        post_url = post.get("url")

        if not post_url:
            raise ValueError("Job post must contain a unique URL.")

        cursor.execute("""
            INSERT INTO job_posts (
                post_url,
                author,
                post_text,
                location,
                job_type,
                posted_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(post_url) DO NOTHING
        """, (
            post_url,
            post.get("author"),
            post.get("text"),
            post.get("location"),
            post.get("job_type"),
            post.get("posted_at")
        ))

        connection.commit()

        cursor.execute(
            "SELECT id FROM job_posts WHERE post_url = ?",
            (post_url,)
        )

        row = cursor.fetchone()

        return row["id"]

    finally:
        connection.close()



def save_recruiter(recruiter):
    """Save recruiter information and prevent email duplicates."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        emails = recruiter.get("emails") or [None]
        phones = recruiter.get("phone_numbers") or [None]

        recruiter_ids = []

        for email in emails:

            normalized_email = (
                email.strip().lower() if email else None
            )

            # Check whether recruiter already exists.
            if normalized_email:

                cursor.execute("""
                    SELECT id FROM recruiters
                    WHERE email = ?
                """, (normalized_email,))

                row = cursor.fetchone()

                if row:
                    recruiter_ids.append(row["id"])
                    continue

            # Insert recruiter if not already present.
            cursor.execute("""
                INSERT INTO recruiters (name, email, phone)
                VALUES (?, ?, ?)
            """, (
                recruiter.get("name"),
                normalized_email,
                phones[0]
            ))

            recruiter_ids.append(cursor.lastrowid)

        connection.commit()

        return recruiter_ids

    finally:
        connection.close()




def link_recruiter_to_post(recruiter_id, job_post_id):
    """Connect a recruiter with a job post."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO recruiter_posts (
                recruiter_id,
                job_post_id
            )
            VALUES (?, ?)
            ON CONFLICT(recruiter_id, job_post_id) DO NOTHING
        """, (recruiter_id, job_post_id))

        connection.commit()

    finally:
        connection.close()


def get_all_job_posts():
    """Retrieve all saved job posts."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT * FROM job_posts ORDER BY id DESC")

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_all_recruiters():
    """Retrieve all saved recruiter records."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT * FROM recruiters ORDER BY id DESC")

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def update_recruiter(recruiter_id, name=None, email=None, phone=None):
    """Update an existing recruiter record."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE recruiters
            SET
                name = COALESCE(?, name),
                email = COALESCE(?, email),
                phone = COALESCE(?, phone)
            WHERE id = ?
        """, (name, email, phone, recruiter_id))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def display_database_summary():
    """Display database record counts."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM job_posts")
        total_posts = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM recruiters")
        total_recruiters = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM recruiter_posts")
        total_links = cursor.fetchone()[0]

        print("\n========== DATABASE SUMMARY ==========")
        print(f"Total job posts: {total_posts}")
        print(f"Total recruiter records: {total_recruiters}")
        print(f"Total recruiter-post relationships: {total_links}")

    finally:
        connection.close()


if __name__ == "__main__":

    initialize_database()

    display_database_summary()

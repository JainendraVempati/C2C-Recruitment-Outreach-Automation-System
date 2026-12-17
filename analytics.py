
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px

from config import DATABASE_PATH


# =========================================================
# CONFIGURATION
# =========================================================

OUTPUT_DIR = Path(__file__).resolve().parent / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_database_connection():
    """Connect to the project's SQLite database."""

    return sqlite3.connect(DATABASE_PATH)


def table_exists(connection, table_name):
    """Check whether a database table exists."""

    query = """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name = ?
    """

    result = pd.read_sql_query(
        query,
        connection,
        params=(table_name,)
    )

    return not result.empty


def get_table_data(connection, table_name):
    """Retrieve a complete table safely."""

    if not table_exists(connection, table_name):
        print(f"Warning: Table '{table_name}' does not exist.")
        return pd.DataFrame()

    return pd.read_sql_query(
        f'SELECT * FROM "{table_name}"',
        connection
    )


# =========================================================
# RETRIEVE ANALYTICS DATA
# =========================================================

def get_analytics_data():
    """Retrieve project statistics from SQLite."""

    connection = get_database_connection()

    try:
        job_posts = get_table_data(connection, "job_posts")
        recruiters = get_table_data(connection, "recruiters")
        email_logs = get_table_data(connection, "email_logs")
        outreach = get_table_data(connection, "outreach_tracking")

        return {
            "job_posts": job_posts,
            "recruiters": recruiters,
            "email_logs": email_logs,
            "outreach": outreach
        }

    finally:
        connection.close()


# =========================================================
# CALCULATE METRICS
# =========================================================

def calculate_metrics(data):
    """Calculate the main recruitment analytics metrics."""

    job_posts = data["job_posts"]
    recruiters = data["recruiters"]
    email_logs = data["email_logs"]
    outreach = data["outreach"]

    total_jobs = len(job_posts)
    total_recruiters = len(recruiters)

    emails_sent = 0
    test_activities = 0

    if not email_logs.empty and "status" in email_logs.columns:

        statuses = (
            email_logs["status"]
            .fillna("")
            .astype(str)
            .str.upper()
        )

        emails_sent = int((statuses == "SENT").sum())
        test_activities = int((statuses == "TESTED").sum())

    recruiter_replies = 0
    followups_sent = 0
    awaiting_response = 0

    if not outreach.empty:

        if "replied" in outreach.columns:
            replied = pd.to_numeric(
                outreach["replied"],
                errors="coerce"
            ).fillna(0)

            recruiter_replies = int((replied == 1).sum())

        if "followup_sent" in outreach.columns:
            followups = pd.to_numeric(
                outreach["followup_sent"],
                errors="coerce"
            ).fillna(0)

            followups_sent = int((followups == 1).sum())

        if "replied" in outreach.columns:
            awaiting_response = int(
                (pd.to_numeric(
                    outreach["replied"],
                    errors="coerce"
                ).fillna(0) == 0).sum()
            )

    reply_rate = (
        recruiter_replies / emails_sent * 100
        if emails_sent > 0
        else 0
    )

    return {
        "total_job_posts": total_jobs,
        "total_recruiters": total_recruiters,
        "emails_sent": emails_sent,
        "test_activities": test_activities,
        "recruiter_replies": recruiter_replies,
        "awaiting_response": awaiting_response,
        "followups_sent": followups_sent,
        "reply_rate": round(reply_rate, 2)
    }


# =========================================================
# DISPLAY ANALYTICS
# =========================================================

def display_analytics(metrics):
    """Display the analytics summary in the terminal."""

    print("\n========== RECRUITMENT ANALYTICS ==========\n")

    print(f"Total Job Posts: {metrics['total_job_posts']}")
    print(f"Total Recruiters: {metrics['total_recruiters']}")
    print(f"Emails Successfully Sent: {metrics['emails_sent']}")
    print(f"Test Email Activities: {metrics['test_activities']}")
    print(f"Recruiter Replies: {metrics['recruiter_replies']}")
    print(f"Awaiting Response: {metrics['awaiting_response']}")
    print(f"Follow-ups Sent: {metrics['followups_sent']}")
    print(f"Reply Rate: {metrics['reply_rate']}%")

    print("\n===========================================\n")


# =========================================================
# GENERATE JOB TYPE CHART
# =========================================================

def generate_job_type_chart(job_posts):
    """Generate a chart showing collected opportunities by job type."""

    if not job_posts.empty and "job_type" in job_posts.columns:

        job_counts = (
            job_posts["job_type"]
            .fillna("Unknown")
            .value_counts()
            .reindex(["C2C", "W2", "Full-Time", "Unknown"], fill_value=0)
            .reset_index()
        )

        job_counts.columns = ["Job Type", "Count"]

    else:
        job_counts = pd.DataFrame({
            "Job Type": ["C2C", "W2", "Full-Time"],
            "Count": [0, 0, 0]
        })

    fig = px.bar(
        job_counts,
        x="Job Type",
        y="Count",
        title="Collected Opportunities by Job Type",
        text="Count"
    )

    fig.update_layout(
        xaxis_title="Job Type",
        yaxis_title="Number of Job Posts"
    )

    fig.write_html(OUTPUT_DIR / "job_types.html")


# =========================================================
# GENERATE EMAIL ACTIVITY CHART
# =========================================================

def generate_email_activity_chart(metrics):
    """Compare successfully sent emails with test activities."""

    email_data = pd.DataFrame({
        "Activity": ["Successfully Sent", "Test Activities"],
        "Count": [
            metrics["emails_sent"],
            metrics["test_activities"]
        ]
    })

    fig = px.bar(
        email_data,
        x="Activity",
        y="Count",
        title="Email Activity",
        text="Count"
    )

    fig.update_layout(
        xaxis_title="Email Activity",
        yaxis_title="Number of Activities"
    )

    fig.write_html(OUTPUT_DIR / "email_activity.html")


# =========================================================
# GENERATE RECRUITER RESPONSE CHART
# =========================================================

def generate_recruiter_response_chart(metrics):
    """Show replied versus awaiting-response outreach records."""

    response_data = pd.DataFrame({
        "Response Status": ["Replied", "Awaiting Response"],
        "Count": [
            metrics["recruiter_replies"],
            metrics["awaiting_response"]
        ]
    })

    fig = px.pie(
        response_data,
        names="Response Status",
        values="Count",
        title="Recruiter Response Status",
        hole=0.4
    )

    fig.write_html(OUTPUT_DIR / "recruiter_responses.html")


# =========================================================
# EXPORT CSV REPORT
# =========================================================

def export_analytics_report(metrics):
    """Export analytics metrics to a CSV file."""

    report_data = pd.DataFrame([
        {"Metric": key, "Value": value}
        for key, value in metrics.items()
    ])

    report_data.to_csv(
        OUTPUT_DIR / "analytics_report.csv",
        index=False
    )

    print("CSV report saved successfully.")


# =========================================================
# MAIN ANALYTICS FUNCTION
# =========================================================

def main():

    print("\nGenerating recruitment analytics...")

    data = get_analytics_data()

    metrics = calculate_metrics(data)

    display_analytics(metrics)

    generate_job_type_chart(data["job_posts"])

    generate_email_activity_chart(metrics)

    generate_recruiter_response_chart(metrics)

    export_analytics_report(metrics)

    print("\nAnalytics generation completed.")
    print(f"Reports folder: {OUTPUT_DIR}")


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()

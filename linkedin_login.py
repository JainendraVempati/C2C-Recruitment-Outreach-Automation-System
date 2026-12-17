
import webbrowser


LINKEDIN_LOGIN_URL = "https://www.linkedin.com/login"


def open_linkedin_login():
    """Open LinkedIn's official login page."""

    print("\nOpening LinkedIn login page...")

    try:
        success = webbrowser.open(LINKEDIN_LOGIN_URL)

        if success:
            print("LinkedIn opened in your default browser.")
            print("Please log in manually if required.")
            return True

        print("Unable to open LinkedIn automatically.")
        print("Visit:", LINKEDIN_LOGIN_URL)
        return False

    except Exception as error:
        print(f"Unable to open LinkedIn: {error}")
        return False


def check_linkedin_access():
    """Check whether the user is ready to provide recruitment data."""

    print("\nLINKEDIN ACCESS")
    print("-" * 40)

    print("Use an authorized LinkedIn account or approved data source.")
    print("Recruitment data can also be imported from CSV or JSON.")

    return True


if __name__ == "__main__":
    open_linkedin_login()
    check_linkedin_access()

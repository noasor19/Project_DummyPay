import os
import re

import pytest_html

from utilities.github_issues import find_or_create_issue
import pytest
from playwright.sync_api import Page, expect

from pages.login_page import LoginPage
from utilities.api_client import ApiClient
from utilities.config import (
    SUPABASE_URL,
    SUPABASE_ANON_KEY,
    USER_A_EMAIL,
    USER_A_PASSWORD,
    USER_B_EMAIL,
    USER_B_PASSWORD,
)

# The site is sometimes slow: wait up to 10 seconds (instead of 5) in every expect
expect.set_options(timeout=10_000)


def login_as(page: Page, email: str, password: str):
    if not email or not password:
        pytest.fail("Set the test user's email and password in .env")

    login_page = LoginPage(page)
    login_page.open()
    login_page.login(email, password)

    expect(
        page.get_by_role("heading", name="Dashboard", exact=True)
        ).to_be_visible(timeout=15000)
    return page


@pytest.fixture
def logged_in_page_b(page: Page):
    return login_as(page, USER_B_EMAIL, USER_B_PASSWORD)


@pytest.fixture
def logged_in_page_a(page: Page):
    return login_as(page, USER_A_EMAIL, USER_A_PASSWORD)


@pytest.fixture
def logged_in_users(new_context):
    context_a = new_context()
    context_b = new_context()

    page_a = context_a.new_page()
    page_b = context_b.new_page()

    login_as(page_a, USER_A_EMAIL, USER_A_PASSWORD)
    login_as(page_b, USER_B_EMAIL, USER_B_PASSWORD)

    return page_a, page_b


@pytest.fixture(scope="session")
def api_client_factory(playwright):
    contexts = []

    def create_client(email: str, password: str):
        if not all([
            SUPABASE_URL,
            SUPABASE_ANON_KEY,
            email,
            password,
        ]):
            pytest.fail("Missing API configuration or user credentials")
        
        auth_request = playwright.request.new_context(
            base_url=SUPABASE_URL,
            extra_http_headers={
                "apikey": SUPABASE_ANON_KEY,
            },
        )

        try:
            response = auth_request.post(
                "/auth/v1/token?grant_type=password",
                data={
                    "email": email,
                    "password": password,
                },
            )

            assert response.status == 200, (
                f"API login failed: HTTP {response.status}"
            )

            access_token = response.json()["access_token"]

        finally:
            auth_request.dispose()

        request = playwright.request.new_context(
            base_url=SUPABASE_URL,
            extra_http_headers={
                "apikey": SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {access_token}",
            },
        )

        contexts.append(request)
        return ApiClient(request)

    yield create_client

    for context in contexts:
        context.dispose()


@pytest.fixture(scope="session")
def api_user_a(api_client_factory):
    return api_client_factory(USER_A_EMAIL, USER_A_PASSWORD)


@pytest.fixture(scope="session")
def api_user_b(api_client_factory):
    return api_client_factory(USER_B_EMAIL, USER_B_PASSWORD)


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    # A real XFAIL, rather than a normal skip or an XPASS.
    if report.when != "call":
        return

    if not report.skipped or not hasattr(report, "wasxfail"):
        return

    reason = str(report.wasxfail)
    extras = getattr(report, "extras", [])

    existing_link = re.search(
        r"https://github\.com/[\w.-]+/[\w.-]+/issues/\d+",
        reason,
    )

    issue_url = None

    if existing_link:
        issue_url = existing_link.group(0)

    elif os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_TOKEN"):
        try:
            issue_url = find_or_create_issue(item.nodeid, reason)
        except Exception as error:
            # Reporting problems must not replace the test result.
            message = (
                "Automatic GitHub issue reporting failed: "
                f"{type(error).__name__}"
            )
            print(message)
            extras.append(
                pytest_html.extras.text(message, name="Issue reporting error")
            )

    else:
        extras.append(
            pytest_html.extras.text(
                "Automatic issue creation runs in GitHub Actions only.",
                name="Issue reporting",
            )
        )

    if issue_url:
        print(f"GitHub issue: {issue_url}")
        extras.append(
            pytest_html.extras.url(issue_url, name="GitHub Issue")
        )

    report.extras = extras
import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def github_request(method, path, data=None):
    token = os.environ["GITHUB_TOKEN"]
    repository = os.environ["GITHUB_REPOSITORY"]

    request = Request(
        url=f"https://api.github.com/repos/{repository}/{path}",
        data=json.dumps(data).encode("utf-8") if data is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        method=method,
    )

    with urlopen(request, timeout=15) as response:
        return json.load(response)


def find_or_create_issue(test_id, reason):
    """Reuse an open issue for this test, or create one."""
    marker = f"<!-- pytest-xfail: {test_id} -->"

    page = 1
    while True:
        query = urlencode({
            "state": "open",
            "per_page": 100,
            "page": page,
        })
        issues = github_request("GET", f"issues?{query}")

        for issue in issues:
            if "pull_request" not in issue:
                if marker in (issue.get("body") or ""):
                    return issue["html_url"]

        if len(issues) < 100:
            break

        page += 1

    run_url = (
        f"{os.environ['GITHUB_SERVER_URL']}/"
        f"{os.environ['GITHUB_REPOSITORY']}/actions/runs/"
        f"{os.environ['GITHUB_RUN_ID']}"
    )

    body = (
        f"{marker}\n\n"
        "## Description\n"
        "An automated test finished with an expected failure (XFAIL).\n\n"
        f"## Test\n`{test_id}`\n\n"
        f"## XFAIL reason\n{reason}\n\n"
        "## Expected behavior\n"
        "The test assertions should pass once the underlying issue is fixed.\n\n"
        "## Actual behavior\n"
        "The test failed during execution and pytest classified it as XFAIL.\n\n"
        f"## Run and evidence\n{run_url}\n\n"
        "See the test report and available failure evidence in the run artifacts.\n\n"
        "## Review required\n"
        "Confirm the cause and add reproduction steps, severity and environment details."
    )

    issue = github_request(
        "POST",
        "issues",
        data={
            "title": f"[XFAIL] {test_id}"[:240],
            "body": body,
        },
    )
    return issue["html_url"]
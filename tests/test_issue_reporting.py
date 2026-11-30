import pytest


@pytest.mark.regression
@pytest.mark.xfail(
    reason="Temporary demonstration of automatic GitHub issue reporting.",
    strict=True,
)
def test_demo_xfail_creates_github_issue():
    assert False, "Intentional failure for the reporting demonstration"
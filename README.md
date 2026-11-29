# Project_DummyPay

QA automation final project for [DummyPay](https://dummypay.vercel.app/), a simulated payment system. All balances and transfers are fictional.

The project combines browser tests and API tests using Python, Pytest, and Playwright.

## Documentation

- [STP — System Test Plan](docs/STP.md): scope, approach, risks, and test planning.
- [STD — System Test Description](https://docs.google.com/spreadsheets/d/1Y_ZUYDGZ1byXZvkhO5tmbup2V49RwPb9nf8vtxHdLAc/edit): test cases, priorities, suites, and execution status.

The STD is the reference for planned coverage. Some scenarios remain manual or blocked; an automated test run does not represent every STD scenario.

## Project structure

| Location | Responsibility |
|---|---|
| `pages/` | Page Objects containing UI locators and reusable browser actions |
| `tests/test_*.py` | UI test scenarios and assertions |
| `tests/api/` | API test scenarios and assertions |
| `utilities/api_client.py` | Wrapper around Playwright HTTP requests |
| `utilities/config.py` | Loads configuration from environment variables and `.env` |
| `utilities/test_data.py` | Shared test inputs and expected messages |
| `conftest.py` | Shared fixtures, authentication, and resource cleanup |
| `pytest.ini` | Test discovery, markers, reporting, and browser options |
| `requirements.txt` | Python dependencies |
| `.env.example` | Names of the required environment variables |
| `.github/workflows/tests.yml` | GitHub Actions workflow |
| `docs/STP.md` | System Test Plan |
| `reports/` | Generated HTML report |
| `test-results/` | Generated UI failure screenshots and traces |

Page Objects cover Login, Forgot Password, Dashboard, Wallets, Send Money, Transaction History, Payment Cards, Bank Accounts, Notifications, and Profile & Settings.

## Code hierarchy

### UI tests

UI tests use the Page Object Model.

1. **Tests** describe the scenario and verify the result.
2. **Page Objects** define locators and actions such as filling a form or sending money.
3. **BasePage** stores the Playwright page and provides shared URL navigation.
4. **Playwright** controls the browser.

All page classes inherit from `BasePage`. Page Objects also use Playwright directly for element interactions; not every action passes through `BasePage`.

For example, a bank account test:

1. Receives an authenticated page from a fixture.
2. Creates a `BankAccountsPage` object.
3. Opens and fills the form.
4. Submits it.
5. Checks that the account appears.
6. Removes the account created by the test.

This separates test expectations from the details of interacting with the page.

### API tests

API tests use a separate request layer:

1. **Tests** prepare requests and check HTTP responses and server data.
2. **ApiClient** exposes `get`, `post`, `patch`, and `delete`.
3. **Playwright APIRequestContext** sends the HTTP requests.
4. **The server** authenticates the caller, checks permissions, and processes the operation.

API tests do not use Page Objects or open a browser.

### Shared configuration

`config.py` loads environment settings. Fixtures use these settings to authenticate users, and tests use `test_data.py` for shared inputs where appropriate.

## Fixtures and authentication

Fixtures in `conftest.py` prepare resources before tests and close them when their scope ends.

### UI fixtures

- `logged_in_page_a`: logs in as user A.
- `logged_in_page_b`: logs in as user B.
- `logged_in_users`: creates two separate browser contexts and returns one authenticated page for each user.

UI fixtures use function scope so each test starts with a fresh browser context.

Tests that need both users simultaneously use `logged_in_users`. The separate contexts prevent one user's login from replacing the other's.

### API fixtures

- `api_client_factory`: authenticates users and creates authorized API clients.
- `api_user_a`: returns the API client for user A.
- `api_user_b`: returns the API client for user B.

These three fixtures use `scope="session"`. Each requested user is authenticated once per Pytest process, and its client is reused across tests. Request contexts are disposed of at the end of the session.

The API key identifies the project. The bearer access token identifies the authenticated user.

Only the authorized clients are reused. Wallet balances, transactions, and other test data are requested again whenever the tests need current server values.

This approach assumes that the test run finishes before the access tokens expire. It does not implement automatic token refresh.

## Choosing between UI and API tests

The choice depends on what the test must prove.

| Use UI tests when checking | Use API tests when checking |
|---|---|
| User navigation and complete browser workflows | Server permissions and access restrictions |
| Form fields and validation messages | Requests that bypass browser validation |
| Visible account details and masked numbers | Exact balance changes |
| Filters, notifications, and displayed results | Repeated requests and duplicate-charge prevention |
| Login and logout behavior in the browser | Authentication responses and access without login |

For example:

- Adding a payment card through the UI checks the form and the displayed card.
- Reading or updating wallets through the API checks server data and restrictions directly.
- Repeating a transfer with the same idempotency key checks that the user is charged only once.
- Attempting to delete another user's bank account checks ownership enforcement.

UI coverage confirms what the user can do and see. API coverage confirms behavior and protections at the server boundary.

Some overlap is intentional. Login is tested through the UI for browser behavior and through the API for authentication responses.

## API coverage

API tests are organized into four files:

| File | Coverage |
|---|---|
| `test_auth_api.py` | Valid and invalid login, wallet access with and without authentication |
| `test_send_money_api.py` | Exact balance updates and prevention of duplicate charges |
| `test_wallets_api.py` | Blocking direct wallet balance modification |
| `test_bank_accounts_api.py` | Blocking deletion of another user's bank account |

Transfer amounts are checked in integer minor units, such as 100 agorot for ILS 1.00, to avoid floating-point rounding errors.

When currencies differ, balance changes are compared with the amounts in the transfer quote.

A successful HTTP status alone is not enough to prove a business result. Tests also inspect returned data and read the affected records again.

## Test data and independence

The project uses two registered test users, A and B.

- Tests create their own records when practical.
- Unique names identify cards and bank accounts created by a test.
- `finally` blocks perform cleanup where the application supports deletion.
- Profile tests restore the original display name.
- Transfers create persistent transaction records and change fictional balances.
- Some tests require existing data, such as incoming and outgoing transactions.

Run the suite sequentially. Concurrent runs or manual activity using the same accounts can affect balance, history, and notification assertions.

## Installation

Python 3.12 is used in CI and is recommended for local execution.

From the project root, create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Select `.venv\Scripts\python.exe` as the Python interpreter in VS Code.

Install the dependencies and Chromium:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

## Environment configuration

Copy the example file:

```powershell
Copy-Item .env.example .env
```

Set these variables in `.env`:

```dotenv
BASE_URL=https://dummypay.vercel.app
USER_A_EMAIL=
USER_A_PASSWORD=
USER_B_EMAIL=
USER_B_PASSWORD=
SUPABASE_URL=
SUPABASE_ANON_KEY=
```

Use two different registered test accounts. The transfer tests require a funded ILS wallet for the sender.

`.env` is local and must not be committed. `.env.example` documents the variable names without storing credentials.

Existing environment variables take precedence over values loaded from `.env`, allowing the same code to run in GitHub Actions.

## Running tests

Run commands from the project root using the configured Python environment.

All tests:

```powershell
python -m pytest
```

UI tests only:

```powershell
python -m pytest tests/ --ignore=tests/api
```

API tests only:

```powershell
python -m pytest tests/api/
```

Smoke tests:

```powershell
python -m pytest -m smoke
```

Regression tests:

```powershell
python -m pytest -m regression
```

One test file:

```powershell
python -m pytest tests/test_bank_accounts.py
```

One test by name:

```powershell
python -m pytest tests/test_bank_accounts.py -k test_bank_01
```

Show the browser during UI execution:

```powershell
python -m pytest tests/test_bank_accounts.py --headed
```

Show diagnostic print output:

```powershell
python -m pytest tests/api/ -s
```

If the environment is not activated, replace `python` with `.\.venv\Scripts\python.exe`.

## Smoke and regression markers

- **Smoke** identifies critical scenarios for a quick system check.
- **Regression** identifies scenarios included in the full regression suite.
- A test can have both markers.

Markers allow selective local execution. The current CI workflow runs all collected tests, without marker filtering.

## Reports and failure evidence

Pytest generates a self-contained HTML report at:

```text
reports/report.html
```

Open it in a browser to inspect test results and failures.

UI failure evidence is saved under `test-results/`:

- Screenshots are captured on failure.
- Playwright traces are retained on failure.

To inspect a trace:

```powershell
python -m playwright show-trace "path\to\trace.zip"
```

Generated reports, screenshots, and traces are excluded from normal source commits.

## Known bug and expected failure

The duplicate payment card test is marked `xfail` because the application accepts duplicate cards.

- `XFAIL` means the test failed as expected for a known issue.
- It does not mean that the application behavior is correct or the bug is fixed.
- With `strict=True`, an unexpected pass fails the run and prompts a review of whether the bug has been fixed.

The issue remains documented in the STD and GitHub Issues.

## Continuous integration

The GitHub Actions workflow runs:

- On pull requests targeting `main`.
- Every day at 00:00 UTC.
- Manually through `workflow_dispatch`.

The job uses Ubuntu, Python 3.12, and Chromium. It installs dependencies and runs:

```text
python -m pytest
```

The job has a 15-minute timeout.

Required GitHub Actions repository secrets:

```text
USER_A_EMAIL
USER_A_PASSWORD
USER_B_EMAIL
USER_B_PASSWORD
SUPABASE_URL
SUPABASE_ANON_KEY
```

The workflow attempts to upload `reports/` and `test-results/` even when tests fail. The artifact is named `test-results` and is retained for seven days.

Download and extract the artifact to open the HTML report and inspect available failure evidence.

## Team workflow

Each team member works on a separate branch in the shared repository.

1. Save changes in a commit.
2. Synchronize with `main` and resolve conflicts.
3. Run the affected tests.
4. Push the branch and open a pull request.
5. Review the code and CI results.
6. Merge after the required approval and checks.

Coordinate changes to shared files such as `conftest.py`, configuration, and API utilities. Before merging, compare new scenarios with the STD and existing tests to avoid accidental duplication.
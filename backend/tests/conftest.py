"""Sets the test database before anything else, so tests don't delete the real one."""
import os

os.environ.update(DATABASE_URL="sqlite:///test.db", JIRA_CLIENT_ID="", JIRA_CLIENT_SECRET="",
                  HOURLY_RATE="500")

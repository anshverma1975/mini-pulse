"""Fake Jira for the demo and the tests."""
import random

import httpx

EPICS = ["Accounts and sign-in", "Mentor scheduling", "Request handling", "Reports and admin",
         "Notifications", "Student onboarding", "Session booking", "Progress tracking",
         "Search and filters", "Audit and security", "Mobile layout", "Data import"]
ACTIONS = ["Build", "Test", "Fix validation in", "Add filters to", "Handle errors in",
           "Redesign", "Write tests for", "Speed up"]
AREAS = ["login page", "calendar view", "review queue", "audit log", "CSV upload",
         "email reminders", "progress form", "role checks", "profile page", "search",
         "notifications", "export", "settings page", "dashboard", "session booking", "password reset"]
TOTAL = 120
# how many issues each person gets, and how often theirs are finished (uneven on purpose)
SHARE = [30, 22, 18, 14, 10, 7, 5, 3]
FINISHED = [0.85, 0.7, 0.55, 0.9, 0.4, 0.75, 0.3, 0.6]


def issue(n: int) -> dict:
    pick = random.Random(n)  # same seed, so the data is the same every time
    person = pick.choices(range(len(SHARE)), SHARE)[0]
    if pick.random() < FINISHED[person]:
        status, category = "Done", "done"
    elif pick.random() < 0.4:
        status, category = "In Progress", "indeterminate"
    else:
        status, category = "To Do", "new"
    epic = (n - 1) // 10 * 10 + 1  # every 10th issue is an epic, the next 9 go under it
    result = {
        "id": str(10000 + n), "key": f"DEMO-{n}",
        "fields": {
            "summary": f"{ACTIONS[(n // 16) % len(ACTIONS)]} {AREAS[n % len(AREAS)]}",
            "issuetype": {"name": "Bug" if n % 7 == 0 else "Task"},
            "status": {"name": status, "statusCategory": {"key": category}},
            "assignee": {"accountId": f"acc-{person + 1}", "displayName": "Never Stored"},
            "timespent": 0 if category == "new" else pick.randint(1, 8) * 1800,
            "updated": "2026-12-20T10:00:00.000+0530",
        },
    }
    if n == epic:
        result["fields"]["issuetype"] = {"name": "Epic"}
        result["fields"]["summary"] = EPICS[(n - 1) // 10]
    else:
        result["fields"]["parent"] = {"key": f"DEMO-{epic}"}
    return result


def handler(request: httpx.Request) -> httpx.Response:
    issues = [issue(n) for n in range(1, TOTAL + 1)]
    if request.url.path.endswith("approximate-count"):
        return httpx.Response(200, json={"count": len(issues)})
    start = int(request.url.params.get("nextPageToken", 0))
    end = start + 25
    body = {"issues": issues[start:end], "isLast": end >= len(issues)}
    if not body["isLast"]:
        body["nextPageToken"] = str(end)
    return httpx.Response(200, json=body)


transport = httpx.MockTransport(handler)

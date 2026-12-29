"""Fake Jira for the demo and the tests."""
import httpx

EPICS = ["Accounts and sign-in", "Mentor scheduling", "Request handling", "Reports and admin"]
ACTIONS = ["Build", "Test", "Fix validation in", "Add filters to", "Handle errors in"]
AREAS = ["login page", "calendar view", "review queue", "audit log", "CSV upload",
         "email reminders", "progress form", "role checks", "profile page", "search",
         "notifications", "export", "settings page", "dashboard", "session booking", "password reset"]
STATUSES = [("To Do", "new"), ("In Progress", "indeterminate"), ("Done", "done"), ("Done", "done")]


def issue(n: int) -> dict:
    status, category = STATUSES[n % len(STATUSES)]
    epic = (n - 1) // 20 * 20 + 1  # every 20th issue is an epic, the next 19 go under it
    result = {
        "id": str(10000 + n), "key": f"DEMO-{n}",
        "fields": {
            "summary": f"{ACTIONS[n % len(ACTIONS)]} {AREAS[n % len(AREAS)]}",
            "issuetype": {"name": "Bug" if n % 7 == 0 else "Task"},
            "status": {"name": status, "statusCategory": {"key": category}},
            "assignee": {"accountId": f"acc-{n % 5}", "displayName": "Never Stored"},
            "timespent": (n % 6 + 1) * 1800,
            "updated": "2026-12-20T10:00:00.000+0530",
        },
    }
    if n == epic:
        result["fields"]["issuetype"] = {"name": "Epic"}
        result["fields"]["summary"] = EPICS[(n - 1) // 20]
    else:
        result["fields"]["parent"] = {"key": f"DEMO-{epic}"}
    return result


def handler(request: httpx.Request) -> httpx.Response:
    issues = [issue(n) for n in range(1, 81)]
    if request.url.path.endswith("approximate-count"):
        return httpx.Response(200, json={"count": len(issues)})
    start = int(request.url.params.get("nextPageToken", 0))
    end = start + 25
    body = {"issues": issues[start:end], "isLast": end >= len(issues)}
    if not body["isLast"]:
        body["nextPageToken"] = str(end)
    return httpx.Response(200, json=body)


transport = httpx.MockTransport(handler)

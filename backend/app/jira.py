"""Calls the Jira API (pages, rate limit, retry, new token)."""
import time
from collections.abc import Callable, Iterator

import httpx

FIELDS = "summary,issuetype,status,assignee,timespent,updated,parent"
ATTEMPTS = 5


class JiraError(Exception):
    pass


class Jira:
    def __init__(self, http: httpx.Client, cloud_id: str, token: str,
                 refresh: Callable[[], str], sleep: Callable[[float], None] = time.sleep):
        self.http, self.token, self.refresh, self.sleep = http, token, refresh, sleep
        self.base = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3"

    def request(self, method: str, path: str, **kwargs) -> dict:
        refreshed = False
        problem = "no response"
        for attempt in range(ATTEMPTS):
            wait = 2**attempt
            try:
                response = self.http.request(
                    method, self.base + path,
                    headers={"Authorization": f"Bearer {self.token}"}, **kwargs)
            except httpx.TransportError as error:
                problem = type(error).__name__
                self.sleep(wait)
                continue
            if response.status_code == 401 and not refreshed:
                self.token, refreshed = self.refresh(), True
                continue
            if response.status_code == 429 or response.status_code >= 500:
                problem = f"HTTP {response.status_code}"
                retry_after = response.headers.get("Retry-After", "")
                self.sleep(min(int(retry_after), 60) if retry_after.isdigit() else wait)
                continue
            if response.is_error:
                raise JiraError(f"Jira returned HTTP {response.status_code}")
            return response.json()
        raise JiraError(f"Gave up after {ATTEMPTS} attempts: {problem}")

    def pages(self, jql: str) -> Iterator[list[dict]]:
        params = {"jql": jql, "fields": FIELDS, "maxResults": 100}
        while True:
            data = self.request("GET", "/search/jql", params=params)
            yield data["issues"]
            if data.get("isLast") or not data.get("nextPageToken"):
                return
            params["nextPageToken"] = data["nextPageToken"]

    def count(self, jql: str) -> int:
        return self.request("POST", "/search/approximate-count", json={"jql": jql})["count"]

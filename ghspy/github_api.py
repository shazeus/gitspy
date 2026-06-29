"""GitHub API client for GhSpy."""

import json
import os
import sys

import requests


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token=None):
        self.token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        self.json_errors = False
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GhSpy",
        })
        if self.token:
            self.session.headers["Authorization"] = f"token {self.token}"

    def _exit_error(self, message, error_type="api_error"):
        if self.json_errors:
            print(json.dumps({"error": {"type": error_type, "message": message}}, indent=2))
        else:
            print(message)
        sys.exit(1)

    def _get(self, endpoint, params=None):
        url = f"{self.BASE_URL}{endpoint}"
        try:
            resp = self.session.get(url, params=params, timeout=20)
        except requests.RequestException as exc:
            self._exit_error(f"GitHub API request failed: {exc}", error_type="request_error")
        if resp.status_code == 403 and "rate limit" in resp.text.lower():
            self._exit_error(
                "GitHub API rate limit exceeded. Set GH_TOKEN or GITHUB_TOKEN for higher limits.",
                error_type="rate_limit",
            )
        if resp.status_code == 404:
            self._exit_error(f"Not found: {endpoint}", error_type="not_found")
        resp.raise_for_status()
        return resp.json()

    def _get_paginated(self, endpoint, params=None, max_pages=5):
        params = params or {}
        params.setdefault("per_page", 100)
        results = []
        for page in range(1, max_pages + 1):
            params["page"] = page
            data = self._get(endpoint, params)
            if not data:
                break
            results.extend(data)
        return results

    def get_user(self, username):
        return self._get(f"/users/{username}")

    def get_repos(self, username, max_pages=3):
        return self._get_paginated(
            f"/users/{username}/repos",
            params={"sort": "updated"},
            max_pages=max_pages,
        )

    def get_events(self, username, max_pages=3):
        return self._get_paginated(
            f"/users/{username}/events/public",
            max_pages=max_pages,
        )

    def get_repo_commits(self, owner, repo, author=None, max_pages=2):
        params = {}
        if author:
            params["author"] = author
        return self._get_paginated(
            f"/repos/{owner}/{repo}/commits",
            params=params,
            max_pages=max_pages,
        )

    def get_orgs(self, username):
        return self._get(f"/users/{username}/orgs")

    def get_followers(self, username):
        return self._get_paginated(f"/users/{username}/followers", max_pages=2)

    def get_following(self, username):
        return self._get_paginated(f"/users/{username}/following", max_pages=2)

    def get_gists(self, username):
        return self._get_paginated(f"/users/{username}/gists", max_pages=2)

    def get_rate_limit(self):
        return self._get("/rate_limit")

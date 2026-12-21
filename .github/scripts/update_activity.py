import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone

USERNAME = "sepehrtaji-dev"
README = "README.md"
START = "<!-- ACTIVITY_TABLE_START -->"
END = "<!-- ACTIVITY_TABLE_END -->"
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def github_get(path):
    request = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Authorization": f"Bearer {TOKEN}",
            "User-Agent": "profile-activity-updater",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def clean_cell(value):
    return re.sub(r"\\s+", " ", str(value)).replace("|", "\\|").strip()


def main():
    repositories = github_get(
        f"/users/{USERNAME}/repos?type=owner&sort=pushed&direction=desc&per_page=100"
    )
    public_repositories = [
        repo for repo in repositories
        if not repo.get("private")
        and not repo.get("fork")
        and repo.get("name") != USERNAME
    ][:10]

    commits = []
    for repo in public_repositories:
        try:
            latest = github_get(
                f"/repos/{USERNAME}/{repo['name']}/commits?per_page=1"
            )
            if not latest:
                continue
            commit = latest[0]
            details = commit.get("commit", {})
            message = details.get("message", "").splitlines()[0]
            date = details.get("author", {}).get("date", "")
            commits.append({
                "date": date,
                "repo": repo["name"],
                "message": message,
                "url": commit.get("html_url", ""),
            })
        except (urllib.error.HTTPError, urllib.error.URLError, KeyError, IndexError):
            continue

    commits.sort(key=lambda item: item["date"], reverse=True)
    rows = ["| Date | Repository | Commit |", "|:--|:--|:--|"]
    for item in commits[:8]:
        try:
            date = datetime.fromisoformat(item["date"].replace("Z", "+00:00"))
            date_text = date.astimezone(timezone.utc).strftime("%Y-%m-%d")
        except ValueError:
            date_text = "—"
        repo_link = f"[{clean_cell(item['repo'])}](https://github.com/{USERNAME}/{item['repo']})"
        commit_link = f"[{clean_cell(item['message'])[:90]}]({item['url']})"
        rows.append(f"| {date_text} | {repo_link} | {commit_link} |")

    if len(rows) == 2:
        rows.append("| No public commits found yet. | | |")

    with open(README, "r", encoding="utf-8") as file:
        content = file.read()
    start = content.find(START)
    end = content.find(END)
    if start < 0 or end < 0 or end <= start:
        raise RuntimeError("Activity table markers are missing or out of order.")

    updated = content[:start + len(START)] + "\\n" + "\\n".join(rows) + "\\n" + content[end:]
    if updated != content:
        with open(README, "w", encoding="utf-8", newline="\\n") as file:
            file.write(updated)


if __name__ == "__main__":
    main()

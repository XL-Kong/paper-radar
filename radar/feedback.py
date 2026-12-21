"""Read 👍/👎 checkboxes from digest issues and manage the issue lifecycle.

Issues are the source of truth for feedback: every run re-reads them, so
un-ticking a box later also removes that feedback.
"""
import datetime as dt
import json
import re
import subprocess

LABEL = "digest"
BOX = re.compile(r"^\s*- \[[xX]\] .*<!--fb:(like|dislike):(\S+?)-->", re.M)


def gh(*args, input=None):
    return subprocess.run(["gh", *args], check=True, capture_output=True,
                          text=True, input=input).stdout


def digest_issues(limit=300):
    out = gh("issue", "list", "--label", LABEL, "--state", "all", "--limit", str(limit),
             "--json", "number,body,createdAt,state")
    return json.loads(out)


def collect(digested):
    """Return (likes, dislikes) as paper dicts with the date feedback applies from."""
    by_id = {d["id"]: d for d in digested}
    likes, dislikes = {}, {}
    for issue in digest_issues():
        date = issue["createdAt"][:10]
        for label, pid in BOX.findall(issue["body"] or ""):
            if pid in by_id:
                row = {**by_id[pid], "date": date}
                (likes if label == "like" else dislikes)[pid] = row
    # A paper both liked and disliked (e.g. in two issues) cancels out.
    both = likes.keys() & dislikes.keys()
    return ([v for k, v in likes.items() if k not in both],
            [v for k, v in dislikes.items() if k not in both])


def ensure_label():
    gh("label", "create", LABEL, "--color", "5319e7",
       "--description", "Daily paper digest", "--force")


def open_issue(title, body):
    return gh("issue", "create", "--label", LABEL, "--title", title, "--body", body).strip()


def close_old(days):
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    for issue in digest_issues():
        created = dt.datetime.fromisoformat(issue["createdAt"].replace("Z", "+00:00"))
        if issue["state"] == "OPEN" and created < cutoff:
            gh("issue", "close", str(issue["number"]), "--reason", "completed")

"""Fetch the contribution calendar and repo metadata -> data/github.json.

With GH_TOKEN set (the workflow passes its own token) it uses the GraphQL API.
Without one it falls back to the public contributions page + REST API, so it
also works on a laptop with no setup. Standard library only.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "github.json"
UA = {"User-Agent": "profile-readme-renderer"}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC,
                 orderBy: {field: CREATED_AT, direction: DESC}) {
      nodes { name stargazerCount homepageUrl pushedAt createdAt isFork }
    }
  }
}"""


def _get(url, headers=None, data=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


def via_graphql(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    res = json.loads(_get("https://api.github.com/graphql",
                          {"Authorization": f"bearer {token}", "Content-Type": "application/json"}, body))
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    user = res["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [{"date": d["date"], "count": d["contributionCount"]}
            for w in cal["weeks"] for d in w["contributionDays"]]
    repos = {r["name"]: {"stars": r["stargazerCount"], "homepage": r["homepageUrl"] or "",
                         "pushed": r["pushedAt"], "created": r["createdAt"], "fork": r["isFork"]}
             for r in user["repositories"]["nodes"]}
    return days, repos


def via_public(login):
    html = _get(f"https://github.com/users/{login}/contributions")
    ids = {cid: d for d, cid in re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)"', html)}
    counts = {}
    for cid, tip in re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)</tool-tip>', html):
        m = re.match(r"(\d[\d,]*|No) contribution", tip)
        if cid in ids and m:
            counts[ids[cid]] = 0 if m.group(1) == "No" else int(m.group(1).replace(",", ""))
    if not counts:
        raise RuntimeError("could not parse the contributions page")
    days = [{"date": d, "count": c} for d, c in sorted(counts.items())]
    raw = json.loads(_get(f"https://api.github.com/users/{login}/repos?per_page=100"))
    repos = {r["name"]: {"stars": r["stargazers_count"], "homepage": r["homepage"] or "",
                         "pushed": r["pushed_at"], "created": r["created_at"], "fork": r["fork"]}
             for r in raw}
    return days, repos


def main():
    profile = json.loads((ROOT / "data" / "profile.json").read_text())
    login = os.environ.get("GH_PROFILE_USER") or profile["handle"]
    token = os.environ.get("GH_TOKEN")
    days = repos = None
    for name, fn in (("graphql", lambda: via_graphql(login, token)), ("public", lambda: via_public(login))):
        if name == "graphql" and not token:
            continue
        try:
            days, repos = fn()
            break
        except Exception as e:
            print(f"{name} fetch failed: {e}", file=sys.stderr)
    if days is None:  # keep yesterday's data rather than fail the run
        print(f"keeping the existing {OUT.name}", file=sys.stderr)
        return
    head = {"login": login, "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
    rows = [f' "{k}": {json.dumps(v)}' for k, v in head.items()]
    rows.append(' "days": [\n' + ",\n".join("  " + json.dumps(d) for d in days) + "\n ]")
    rows.append(' "repos": {\n' + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}"
                                            for k, v in sorted(repos.items())) + "\n }")
    OUT.write_text("{\n" + ",\n".join(rows) + "\n}\n")
    print(f"{login}: {sum(d['count'] for d in days)} contributions, {len(repos)} repos -> {OUT}")


if __name__ == "__main__":
    main()

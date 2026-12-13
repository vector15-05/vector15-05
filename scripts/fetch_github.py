"""Fetch the public repo list -> data/github.json.

The whoami terminal shows how many original (non-fork) repos there are. The file
only changes when a repo is added, removed or forked, so the daily workflow only
commits when that count can change. GH_TOKEN is optional (it raises the API rate
limit). Standard library only.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "github.json"


def repos(login, token):
    headers = {"User-Agent": "profile-readme-renderer", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    out, page = {}, 1
    while True:
        url = f"https://api.github.com/users/{login}/repos?per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            batch = json.loads(r.read())
        out.update({x["name"]: {"fork": x["fork"]} for x in batch})
        if len(batch) < 100:
            return out
        page += 1


def main():
    profile = json.loads((ROOT / "data" / "profile.json").read_text())
    login = os.environ.get("GH_PROFILE_USER") or profile["handle"]
    try:
        data = repos(login, os.environ.get("GH_TOKEN"))
    except Exception as e:  # keep the last good file rather than fail the run
        print(f"fetch failed ({e}); keeping {OUT.name}", file=sys.stderr)
        return
    OUT.write_text("{\n \"repos\": {\n" + ",\n".join(
        f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(data.items())) + "\n }\n}\n")
    print(f"{login}: {len(data)} repos ({sum(not v['fork'] for v in data.values())} original) -> {OUT}")


if __name__ == "__main__":
    main()

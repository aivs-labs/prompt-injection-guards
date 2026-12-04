#!/usr/bin/env python3
"""Vet every package a guard would install, before anything is installed.

Input: pip's --dry-run --report JSON files in .work/deps/. For each package it records:
- OSV: every advisory for the package, any version. MAL-* ids and "malicious" advisories mean the package itself
  was published with malicious code at some point (a compromise). Other advisories are ordinary bugs; the ones that
  still affect the resolved version are listed separately.
- PyPI downloads in the last month (pypistats.org) and the GitHub stars of the linked repository.
Writes results/dependency-vetting.json and prints a table. Standard library only.
"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPS = ROOT / ".work" / "deps"
OUT = ROOT / "results" / "dependency-vetting.json"


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers={"User-Agent": "dependency-check", "Content-Type": "application/json", **(headers or {})})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (attempt + 1))
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None


def osv(name, version):
    every = (get("https://api.osv.dev/v1/query", {"package": {"name": name, "ecosystem": "PyPI"}}) or {}).get("vulns", [])
    now = (get("https://api.osv.dev/v1/query", {"version": version, "package": {"name": name, "ecosystem": "PyPI"}}) or {}).get("vulns", [])
    # a malicious release, not a bug that "a malicious user" could exploit
    malicious = [v["id"] for v in every if v["id"].startswith("MAL-") or any(
        w in (v.get("summary", "") + " " + v.get("details", "")).lower() for w in ("malicious code", "supply chain compromise", "compromised release"))]
    return {"advisories_any_version": len(every), "malicious": malicious,
            "open_for_this_version": [v["id"] for v in now]}


def github_repo(meta):
    urls = list(meta.get("project_url") or []) + [meta.get("home_page") or ""]
    for u in urls:
        m = re.search(r"github\.com/([\w.-]+)/([\w.-]+)", u)
        if m:
            return f"{m.group(1)}/{m.group(2).removesuffix('.git')}"
    return None


def stars(repo, token):
    if not repo:
        return None
    d = get(f"https://api.github.com/repos/{repo}", headers={"Authorization": f"Bearer {token}"} if token else None)
    return d and {"repo": d["full_name"], "stars": d["stargazers_count"], "archived": d["archived"], "owner": d["owner"]["login"]}


def downloads(name):
    d = get(f"https://pypistats.org/api/packages/{name.lower()}/recent")
    return d and d["data"]["last_month"]


def main():
    token = sys.argv[1] if len(sys.argv) > 1 else ""
    packages = {}
    for f in sorted(DEPS.glob("*.json")):
        for item in json.load(open(f))["install"]:
            meta = item["metadata"]
            key = meta["name"].lower().replace("_", "-")
            packages.setdefault(key, {"name": meta["name"], "version": meta["version"], "meta": meta, "used_by": []})
            packages[key]["used_by"].append(f.stem)
    rows = []
    for key, p in sorted(packages.items()):
        row = {"name": p["name"], "version": p["version"], "used_by": p["used_by"], **osv(p["name"], p["version"]),
               "downloads_last_month": downloads(p["name"]), "github": stars(github_repo(p["meta"]), token)}
        rows.append(row)
        gh = row["github"] or {}
        print(f"{p['name']:<32} {p['version']:<14} dl/month={row['downloads_last_month'] or '?':>12} "
              f"stars={gh.get('stars', '?'):>7} malicious={row['malicious'] or '-'} open={len(row['open_for_this_version'])} "
              f"{'ARCHIVED' if gh.get('archived') else ''} [{','.join(p['used_by'])}]", flush=True)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()

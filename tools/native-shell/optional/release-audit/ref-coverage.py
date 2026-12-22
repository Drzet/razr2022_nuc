#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Which branch tips and documented commits survive if topic branches are deleted.

Read-only. Run in a full clone after `git fetch --prune --tags origin`.
  ref-coverage.py [--keep BRANCH ...] [--repo OWNER/NAME]
Kept refs are main, every tag and each --keep branch. Every other branch is
assumed deleted. Exit 1 if a documented commit or a tip would lose its last ref.
Never creates, moves or deletes a ref.
"""
import argparse
import re
import subprocess
import sys


def git(*a, ok=False):
    p = subprocess.run(["git", *a], capture_output=True, text=True, errors="replace")
    if p.returncode and not ok:
        sys.exit("STOP: git " + " ".join(a[:3]) + ": " + p.stderr.strip())
    return p.stdout


def commits_from(refs):
    return set(git("rev-list", *refs).split()) if refs else set()


def audit(repo, keep):
    if git("rev-parse", "--is-shallow-repository").strip() != "false":
        sys.exit("STOP: shallow clone, reachability would be wrong")
    heads = {}
    for line in git("for-each-ref", "--format=%(refname) %(objectname)", "refs/remotes/origin").splitlines():
        name, sha = line.split()
        name = name.removeprefix("refs/remotes/origin/")
        if name != "HEAD":
            heads[name] = sha
    if "main" not in heads:
        sys.exit("STOP: origin/main missing")
    tags = git("for-each-ref", "--format=%(refname)", "refs/tags").split()
    for k in keep:
        if k not in heads:
            sys.exit("STOP: no such branch " + k)
    in_main = commits_from([heads["main"]])
    in_tags = commits_from(tags)
    in_keep = commits_from([heads[k] for k in keep])
    kept = in_main | in_tags | in_keep

    def where(sha):
        return "main" if sha in in_main else "tag" if sha in in_tags else "kept" if sha in in_keep else "NONE"

    # Links in the documentation of main and of every branch tip.
    url = re.compile(r"github\.com/" + re.escape(repo) + r"/(?:commit|blob|tree|raw)/([0-9a-f]{40})\b", re.I)
    cited = {}
    for name, sha in heads.items():
        out = git("grep", "-hoIE", r"github\.com/[A-Za-z0-9_./-]+", sha, "--", "*.md", "*.yml", "*.json", "*.sh", ok=True)
        for m in url.finditer(out):
            cited.setdefault(m[1].lower(), set()).add(name)
    rows = []
    for sha in sorted(cited):
        kind = git("cat-file", "-t", sha, ok=True).strip()
        rows.append((sha, where(sha) if kind == "commit" else "ABSENT", cited[sha]))
    tips = [(n, s, where(s), len(set(git("rev-list", s).split()) - kept)) for n, s in sorted(heads.items())]
    return tips, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="append", default=[], metavar="BRANCH")
    ap.add_argument("--repo", default="Drzet/razr2022_nuc")
    a = ap.parse_args()
    tips, rows = audit(a.repo, a.keep)
    print("branch tips (kept by / commits held only by unprotected branches)")
    for n, s, w, lost in tips:
        print(f"  {w:5} {lost:4}  {s[:12]}  {n}")
    print("documented commits not held by main, a tag or a kept branch")
    bad = [r for r in rows if r[1] in ("NONE", "ABSENT")]
    for sha, w, by in bad:
        holders = git("branch", "-r", "--contains", sha, "--format=%(refname:short)", ok=True).split() if w == "NONE" else []
        print(f"  {w:6} {sha}  held by {', '.join(h.removeprefix('origin/') for h in holders) or 'no ref here'}"
              f"  cited in {len(by)} branch(es){', main' if 'main' in by else ''}")
    lost = [t for t in tips if t[2] == "NONE"]
    print(f"{len(rows)} documented commits, {len(bad)} unprotected; {len(tips)} tips, {len(lost)} unprotected")
    return 1 if bad or lost else 0


if __name__ == "__main__":
    sys.exit(main())

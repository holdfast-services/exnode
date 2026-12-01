#!/usr/bin/env python3
"""Lint ratchet: run the ast-grep rules in lint/rules and hold the findings to
lint/baseline.json, which may only shrink.

A rule usually starts with code that already breaks it.  Rather than fix all
of that in one change, the baseline records how many findings of each rule
each file has today.  The check fails when:

  * a file has more findings of a rule than the baseline allows (new debt);
  * a file has fewer (the baseline is stale: run --update to lock the gain in);
  * with --base-dir, the baseline allows more than the base branch's did for a
    rule that already existed there (debt cannot be waved through by editing
    the baseline; only a new rule may start with existing findings).

  python3 -I tools/gate/ratchet.py                      check
  python3 -I tools/gate/ratchet.py --base-dir .base     check, and compare with the base branch
  python3 -I tools/gate/ratchet.py --update             rewrite lint/baseline.json to today's findings

Needs ast-grep from tools/gate (npm ci --prefix tools/gate).  Standard library only.
"""

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
BASELINE = "lint/baseline.json"


def ast_grep() -> str:
    local = ROOT / "tools/gate/node_modules/.bin/ast-grep"
    if local.exists():
        return str(local)
    found = shutil.which("ast-grep")
    if not found:
        sys.exit("ast-grep not found: run `npm ci --prefix tools/gate` first")
    return found


def rule_ids(root: pathlib.Path) -> set[str]:
    ids = set()
    for p in sorted((root / "lint/rules").glob("*.yml")):
        for line in p.read_text().splitlines():
            if line.startswith("id:"):
                ids.add(line.split(":", 1)[1].strip())
    return ids


def findings() -> tuple[dict[str, dict[str, int]], list[dict]]:
    out = subprocess.run([ast_grep(), "scan", "--json=stream"], cwd=ROOT,
                         capture_output=True, text=True)
    if out.returncode not in (0, 1) or (out.returncode == 1 and not out.stdout):
        sys.exit(f"ast-grep scan failed:\n{out.stderr}")
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    items = []
    for line in out.stdout.splitlines():
        if line.strip():
            d = json.loads(line)
            counts[d["ruleId"]][d["file"]] += 1
            items.append(d)
    return {r: dict(sorted(f.items())) for r, f in sorted(counts.items())}, items


def load(path: pathlib.Path) -> dict[str, dict[str, int]]:
    return json.loads(path.read_text()) if path.exists() else {}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="rewrite the baseline to today's findings")
    ap.add_argument("--base-dir", help="a checkout of the base branch, to stop the baseline growing")
    args = ap.parse_args()

    now, items = findings()
    if args.update:
        (ROOT / BASELINE).write_text(json.dumps(now, indent=2) + "\n")
        total = sum(sum(f.values()) for f in now.values())
        print(f"{BASELINE}: {total} finding(s) across {len(now)} rule(s)")
        return 0

    base = load(ROOT / BASELINE)
    problems = []

    for rule in sorted(set(now) | set(base)):
        for file in sorted(set(now.get(rule, {})) | set(base.get(rule, {}))):
            have, allowed = now.get(rule, {}).get(file, 0), base.get(rule, {}).get(file, 0)
            if have > allowed:
                where = [f"{i['file']}:{i['range']['start']['line'] + 1}" for i in items
                         if i["ruleId"] == rule and i["file"] == file]
                msg = next(i["message"] for i in items if i["ruleId"] == rule)
                problems.append(f"new  {rule}  {file}: {have} finding(s), baseline allows {allowed}\n"
                                f"     {msg}\n     at " + ", ".join(where))
            elif have < allowed:
                problems.append(f"gain {rule}  {file}: {have} finding(s), baseline still allows {allowed}; "
                                f"run `python3 -I tools/gate/ratchet.py --update` to lock it in")

    if args.base_dir:
        base_dir = pathlib.Path(args.base_dir).resolve()
        before, old_rules = load(base_dir / BASELINE), rule_ids(base_dir)
        for rule, files in base.items():
            if rule not in old_rules:
                continue  # a new rule may start with the code's existing findings
            for file, allowed in files.items():
                was = before.get(rule, {}).get(file, 0)
                if allowed > was:
                    problems.append(f"grew {rule}  {file}: baseline raised from {was} to {allowed}; "
                                    f"fix the new finding instead of allowing it")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    total = sum(sum(f.values()) for f in now.values())
    report = [f"lint ratchet: {len(rule_ids(ROOT))} rule(s), {total} grandfathered finding(s)"]
    report += problems or ["no new findings"]
    print("\n".join(report))
    if summary:
        with open(summary, "a") as fh:
            fh.write("### Lint ratchet\n\n```\n" + "\n".join(report) + "\n```\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

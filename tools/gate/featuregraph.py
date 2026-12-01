#!/usr/bin/env python3
"""Feature graph: which features this repo has, the code that makes each one,
and the tests, lint rules and checks that prove it.  It lives in features.toml
and renders to docs/FEATURES.md.

  python3 -I tools/gate/featuregraph.py check            validate, and fail if docs/FEATURES.md is stale
  python3 -I tools/gate/featuregraph.py render           rewrite docs/FEATURES.md
  python3 -I tools/gate/featuregraph.py affected FILE... the features a change touches, and whether any is high risk
  python3 -I tools/gate/featuregraph.py affected --git BASE   the same, for the files changed since BASE

`check` fails when the graph is wrong, not when it shows a gap:
  * a source file (per [graph].sources) that no feature claims, so new code must be placed in the graph;
  * a `code` glob that matches nothing, or a test, lint rule, check or dependency that does not exist;
  * docs/FEATURES.md not matching features.toml.
A feature with no tests and no checks is a gap: it is listed, high-risk gaps first, but it does not fail
the check.  The point is to make missing evidence visible, then close it.

The high-risk path list is derived: every file a `risk = "high"` feature claims.
Standard library only (Python 3.11+).
"""

import argparse
import os
import pathlib
import re
import subprocess
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[2]
GRAPH = "features.toml"
DOC = "docs/FEATURES.md"
RISKS = ("high", "medium", "low")
FEATURE_KEYS = {"id", "name", "risk", "summary", "code", "tests", "lint", "checks", "depends"}


def glob_re(glob: str) -> re.Pattern:
    """A path glob: `**/` any directories, `*` within one segment, `?` one character."""
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r"\Z")


def matches(globs, path: str) -> bool:
    return any(glob_re(g).match(path) for g in globs)


def tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    return sorted(p for p in out.stdout.splitlines() if (ROOT / p).is_file())


def lint_rules() -> set[str]:
    ids = set()
    for p in (ROOT / "lint/rules").glob("*.yml"):
        for line in p.read_text().splitlines():
            if line.startswith("id:"):
                ids.add(line.split(":", 1)[1].strip())
    return ids


def proven(f: dict) -> bool:
    return bool(f.get("tests") or f.get("checks"))


def test_exists(ref: str) -> str | None:
    """`path` or `path::name`.  None when it exists, else why not.  The name is a
    function in .rs (fn) and .py (def) files, and any text, such as a test title, otherwise."""
    path, _, name = ref.partition("::")
    p = ROOT / path
    if not p.is_file():
        return f"no such file {path}"
    if name:
        text = p.read_text()
        decl = {".rs": "fn", ".py": "def"}.get(pathlib.Path(path).suffix)
        found = re.search(rf"\b{decl}\s+{re.escape(name)}\b", text) if decl else name in text
        if not found:
            return f"no test named {name!r} in {path}"
    return None


class Graph:
    def __init__(self):
        data = tomllib.loads((ROOT / GRAPH).read_text())
        self.meta = data.get("graph", {})
        self.checks: dict[str, str] = data.get("checks", {})
        self.features: list[dict] = data.get("feature", [])
        self.files = tracked()
        self.sources = [f for f in self.files
                        if matches(self.meta.get("sources", []), f) and not matches(self.meta.get("exclude", []), f)]
        self.claims = {f["id"]: [p for p in self.files if matches(f.get("code", []), p)] for f in self.features}

    def errors(self) -> list[str]:
        errs, ids, rules = [], [f.get("id") for f in self.features], lint_rules()
        seen = set()
        for f in self.features:
            fid = f.get("id", "?")
            if fid in seen:
                errs.append(f"{fid}: duplicate id")
            seen.add(fid)
            for key in sorted(set(f) - FEATURE_KEYS):
                errs.append(f"{fid}: unknown key {key!r}")
            for key in ("id", "name", "risk", "code"):
                if key not in f:
                    errs.append(f"{fid}: missing {key!r}")
            if f.get("risk") not in RISKS:
                errs.append(f"{fid}: risk must be one of {', '.join(RISKS)}")
            for g in f.get("code", []):
                if not any(glob_re(g).match(p) for p in self.files):
                    errs.append(f"{fid}: code {g!r} matches no file")
            for t in f.get("tests", []):
                if why := test_exists(t):
                    errs.append(f"{fid}: test {t!r}: {why}")
            for r in f.get("lint", []):
                if r not in rules:
                    errs.append(f"{fid}: no lint rule {r!r} in lint/rules")
            for c in f.get("checks", []):
                if c not in self.checks:
                    errs.append(f"{fid}: no check {c!r} in [checks]")
            for d in f.get("depends", []):
                if d not in ids:
                    errs.append(f"{fid}: depends on unknown feature {d!r}")
        claimed = {p for ps in self.claims.values() for p in ps}
        for p in self.sources:
            if p not in claimed:
                errs.append(f"{p}: no feature claims this file; add it to a feature's `code` in {GRAPH}")
        return errs

    def high_risk_paths(self) -> list[str]:
        return sorted({p for f in self.features if f.get("risk") == "high" for p in self.claims[f["id"]]})

    def render(self) -> str:
        fs = sorted(self.features, key=lambda f: (RISKS.index(f.get("risk", "low")), f["id"]))
        gaps = [f for f in fs if not proven(f)]
        lines = [
            "# Feature graph",
            "",
            f"Generated from `{GRAPH}` by `tools/gate/featuregraph.py render`; do not edit by hand.",
            "CI fails if this file is stale, if a source file belongs to no feature, or if a named test,",
            "lint rule or check does not exist.",
            "",
            f"{len(fs)} features, {sum(len(f.get('tests', [])) for f in fs)} tests, "
            f"{len(gaps)} with no evidence yet, {len(self.high_risk_paths())} high-risk files.",
            "",
            "```mermaid",
            "flowchart LR",
        ]
        for f in fs:
            ev = f"tests {len(f.get('tests', []))} · lint {len(f.get('lint', []))} · checks {len(f.get('checks', []))}"
            node = f.get("name", f["id"]).replace('"', "'")
            lines.append(f'  {f["id"].replace("-", "_")}["{node}<br/><small>{ev}</small>"]:::{f.get("risk")}'
                         + (":::gap" if not proven(f) else ""))
        for f in fs:
            for d in f.get("depends", []):
                lines.append(f'  {f["id"].replace("-", "_")} --> {d.replace("-", "_")}')
        lines += [
            "  classDef high stroke-width:3px",
            "  classDef medium stroke-width:1.5px",
            "  classDef low stroke-width:1px",
            "  classDef gap stroke-dasharray: 5 5",
            "```",
            "",
            "Thick border: high risk.  Dashed: no tests or checks yet.",
            "",
            "| Feature | Risk | Tests | Lint rules | Checks | Code |",
            "|---|---|---|---|---|---|",
        ]
        for f in fs:
            code = ", ".join(f"`{p}`" for p in self.claims[f["id"]])
            lines.append(f"| **{f.get('name')}** (`{f['id']}`) | {f.get('risk')} | {len(f.get('tests', []))} | "
                         f"{', '.join(f.get('lint', [])) or '-'} | {', '.join(f.get('checks', [])) or '-'} | {code} |")
        lines += ["", "## Gaps", ""]
        if gaps:
            lines += [f"- **{f.get('name')}** ({f.get('risk')} risk): no tests or checks. {f.get('summary', '')}".rstrip()
                      for f in gaps]
        else:
            lines.append("None: every feature has at least one test or check.")
        lines += ["", "## Checks", ""]
        lines += [f"- `{k}`: {v}" for k, v in self.checks.items()]
        lines += ["", "## High-risk paths", "",
                  "A change to any of these waits for the owner's approval; everything else may auto-merge",
                  "once the gate is green.", ""]
        lines += [f"- `{p}`" for p in self.high_risk_paths()]
        return "\n".join(lines) + "\n"

    def affected(self, changed: list[str]) -> list[dict]:
        return [f for f in self.features if any(p in self.claims[f["id"]] or matches(f.get("code", []), p)
                                                for p in changed)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("render")
    a = sub.add_parser("affected")
    a.add_argument("--git", metavar="BASE", help="use the files changed since BASE (git diff BASE...HEAD)")
    a.add_argument("files", nargs="*")
    args = ap.parse_args()
    g = Graph()

    if args.cmd == "render":
        (ROOT / DOC).parent.mkdir(exist_ok=True)
        (ROOT / DOC).write_text(g.render())
        print(f"wrote {DOC}")
        return 0

    if args.cmd == "check":
        errs = g.errors()
        doc = ROOT / DOC
        if not errs and (not doc.exists() or doc.read_text() != g.render()):
            errs.append(f"{DOC} is stale: run `python3 -I tools/gate/featuregraph.py render`")
        gaps = [f for f in g.features if not proven(f)]
        print(f"feature graph: {len(g.features)} features, {len(g.sources)} source files, "
              f"{len(gaps)} feature(s) with no evidence")
        for f in sorted(gaps, key=lambda f: RISKS.index(f.get("risk", "low"))):
            print(f"  gap: {f['id']} ({f.get('risk')} risk) has no tests or checks")
        for e in errs:
            print(f"error: {e}")
        return 1 if errs else 0

    changed = args.files
    if args.git:
        out = subprocess.run(["git", "diff", "--name-only", f"{args.git}...HEAD"], cwd=ROOT,
                             capture_output=True, text=True, check=True)
        changed = out.stdout.split()
    hit = g.affected(changed)
    high = [f for f in hit if f.get("risk") == "high"]
    unplaced = [p for p in changed if p in g.sources and not any(p in ps for ps in g.claims.values())]
    report = [f"{len(changed)} file(s) changed; features touched: {len(hit)}, high risk: {len(high)}"]
    for f in sorted(hit, key=lambda f: RISKS.index(f.get("risk", "low"))):
        report.append(f"  {f.get('risk'):>6}  {f['id']}: {f.get('name')} "
                      f"(tests {len(f.get('tests', []))}, lint {len(f.get('lint', []))}, checks {len(f.get('checks', []))})")
    report += [f"  unplaced: {p}" for p in unplaced]
    report.append("needs owner approval: " + ("yes" if high else "no"))
    print("\n".join(report))
    if out_file := os.environ.get("GITHUB_OUTPUT"):
        with open(out_file, "a") as fh:
            fh.write(f"high_risk={'true' if high else 'false'}\n")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as fh:
            fh.write("### Features this change touches\n\n```\n" + "\n".join(report) + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

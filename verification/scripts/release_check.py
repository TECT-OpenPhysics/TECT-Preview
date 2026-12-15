#!/usr/bin/env python3
"""release_check.py — pre-publication gate for the public GitHub surface.

Usage:
    python verification/scripts/release_check.py        # full gate, exit 0/1

Run before EVERY push to the public remote. Verifies that what is about to
become public satisfies the publication invariants
(governance/publication-tiers.md):

  1. claim ledger valid + CLAIMS.md / BY-CLAIM.md in sync (lint_claims)
  2. all shared generated surfaces in sync, including the proof evidence map
  3. P0 fence: `internal/` is gitignored and never referenced from P1/P2 text
  4. English-only policy: no Hangul in any publishable file
  5. no-overclaim phrase scan on claim/theory/publish surfaces
  6. P2 integrity: publish/ may only cite migration-clean claims
  7. verification baseline: verify_claim.py exists and bundle manifests are commit-stamped
  8. file hygiene: NUL bytes, JSON parse, python AST, oversized files (>5 MB)

Changelog:
  1.0.0 (2026-06-05) first issue.
  1.0.1 (2026-06-05) P0 fence narrowed to file pointers; Hangul regex via escapes (self-match fix).
  1.0.2 (2026-06-05) skip git-ignored build/ area.
  1.0.3 (2026-06-05) english-only scan extended to .html/.js/.css (website shell).
  1.0.4 (2026-06-23) ADR-0001: enumerate via repo_inventory.real_files (git, .gitignore-aware
        incl. committed-by-mistake junk) instead of rglob+SKIP_DIRS; every content pass now
        skips the .tmp.driveupload junk class. SKIP_DIRS kept for the no-git fallback only.
  1.1.0 (2026-07-17) enforce P0 verification baseline: verify_claim entrypoint exists and
        every tracked bundle MANIFEST has a stamped repo_commit, not the publish placeholder.
  1.2.0 (2026-07-23) shared gates include the complete-by-reference global proof
        evidence map and its registry/graph/staleness checks.
  1.3.0 (2026-07-24) shared gates verify the append-only proof-exploration
        ledger before checking its complete evidence-map projection.
"""
__version__ = "1.4.0"
__first_issued__ = "2026-06-05"
__version_issued__ = "2026-12-15"

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from staged_guard import preflight  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", "internal", "__pycache__", ".pytest_cache", "build", ".cache"}
FORBIDDEN = ["essentially proved", "almost closed", "at theorem level",
             "near closure", "conjecturally established"]
PHRASE_SCOPE = ("claims/", "theory/", "publish/", "README.md", "CLAIMS.md")
HANGUL = re.compile("[\u1100-\u11FF\u3130-\u318F\uAC00-\uD7AF]")
CLAIM_ID = re.compile(r"\b([A-F]\d+-[A-Z0-9-]{3,})\b")


def files():
    return iter(preflight(REPO))


def run(label, cmd, errors, *, strict_ast=None):
    r = strict_ast(label, cmd) if strict_ast else None
    if r is None:
        r = subprocess.run(
            [sys.executable, "-X", "utf8"] + cmd, capture_output=True,
            text=True, encoding="utf-8", errors="replace", cwd=REPO,
        )
    print(f"  [{label}] {'PASS' if r.returncode == 0 else 'FAIL'}")
    if r.returncode != 0:
        errors.append(f"{label}: {(r.stdout.strip() or r.stderr.strip())[:300]}")


def publication_checks(paths, errors, warnings):
    """One content pass, one file at a time. Keep separate physical selectors below."""
    from check_path_lengths import scan_paths
    text_types = {".md", ".py", ".json", ".jsonl", ".yml", ".txt", ".tex", ".html", ".js", ".css"}
    fence = re.compile(r"internal/[A-Za-z0-9_./-]*\.[A-Za-z0-9]+")
    phrases = [(p, re.compile(r"(?<![A-Za-z])" + re.escape(p) + r"(?![A-Za-z])")) for p in FORBIDDEN]
    if REPO / ".gitignore" not in paths:
        errors.append("P0 fence: missing .gitignore")
    for f in paths:
        rel = f.relative_to(REPO)
        name = rel.as_posix()
        suffix = f.suffix.lower()
        b = f.read_bytes()
        if len(b) > 5 * 1024 * 1024:
            warnings.append(f"large file (>5MB): {rel} ({len(b)//1024} KB)")
        if suffix not in text_types and name != ".gitignore":
            continue
        try:
            text = b.decode("utf-8")
        except UnicodeError as exc:
            errors.append(f"hygiene: UTF-8 {rel}: {exc}")
            continue
        if name == ".gitignore" and not re.search(r"^internal/\r?$", text, re.M):
            errors.append("P0 fence: 'internal/' missing from .gitignore")
        if (suffix in (".md", ".json", ".py", ".yml")
                and name != "verification/scripts/release_check.py" and fence.search(text)):
            errors.append(f"P0 fence: {rel} cites a FILE under internal/ "
                          "(folder mentions in policy prose are allowed)")
        if suffix in text_types and HANGUL.search(text):
            errors.append(f"english-only: Hangul found in {rel}")
        if name.startswith(PHRASE_SCOPE) and suffix == ".md":
            low = text.lower()
            for ph, pattern in phrases:
                if pattern.search(low):
                    errors.append(f"no-overclaim: '{ph}' in {name}")
        if b"\x00" in b and suffix in (".md", ".py", ".json", ".yml", ".txt"):
            errors.append(f"hygiene: NUL bytes in {rel}")
        if suffix == ".json":
            try:
                json.loads(text)
            except ValueError as exc:
                errors.append(f"hygiene: JSON parse {rel}: {exc}")
        if suffix == ".py" and "archive/legacy" not in str(rel):
            try:
                ast.parse(text)
            except (SyntaxError, ValueError) as exc:
                errors.append(f"hygiene: python parse {rel}: {exc}")
    for label in ("p0-fence", "english-only", "no-overclaim"):
        print(f"  [{label}] done")
    return scan_paths(REPO, paths, 256)


def main(*, strict_ast=None):
    errors, warnings = [], []
    print("RELEASE-CHECK: pre-publication gate")

    # 1+2. generated surfaces in sync (single source: gates.py)
    from gates import SYNC_GATES
    for label, args in SYNC_GATES:
        run(label, ["verification/scripts/" + args[0]] + list(args[1:]), errors, strict_ast=strict_ast)

    # note-PDF presence/freshness (advisory; enforced by commit_watcher --build)
    rp = subprocess.run([sys.executable, "-X", "utf8", "verification/scripts/verify_note_pdfs.py", "--check"],
                        capture_output=True, text=True, encoding="utf-8",
                        errors="replace", cwd=REPO)
    npass = rp.returncode == 0 and "NOTE-PDF: PASS (" in rp.stdout
    print(f"  [note-pdf] {'PASS' if npass else 'WARN'}")
    if not npass:
        warnings.append("note-pdf: current notes lack fresh PDFs -- commit_watcher --build fixes "
                        "(or run: python verification/scripts/verify_note_pdfs.py --build)")

    try:
        offenders = publication_checks(list(files()), errors, warnings)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"RELEASE-CHECK: FAIL (incomplete inventory)\n  ERR inventory: {exc}")
        return 1

    # 6. P2 may only cite migration-clean claims
    cards = {}
    for d in (REPO / "claims").iterdir():
        sj = d / "status.json"
        if d.is_dir() and sj.exists():
            cards[d.name] = json.loads(sj.read_text(encoding="utf-8"))
    for f in (REPO / "publish").rglob("*.md"):
        text = f.read_text(encoding="utf-8", errors="replace")
        for cid in set(CLAIM_ID.findall(text)):
            c = cards.get(cid)
            if c and any(str(p).startswith("legacy:") for p in c["legacy_evidence"]):
                errors.append(f"P2: {f.relative_to(REPO)} cites {cid} which is not migration-clean")
    print("  [p2-clean-citation] done")

    # 7. verification baseline
    if not (REPO / "verification" / "scripts" / "verify_claim.py").exists():
        errors.append("verification baseline: verification/scripts/verify_claim.py missing")
    for manifest in (REPO / "claims").glob("*/bundle/*/MANIFEST.json"):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"verification baseline: MANIFEST parse {manifest.relative_to(REPO)}: {e}")
            continue
        commit = str(data.get("repo_commit", "")).strip()
        if not commit or "TO BE STAMPED" in commit:
            errors.append(f"verification baseline: unstamped repo_commit in {manifest.relative_to(REPO)}")
    print("  [verification-baseline] done")

    print("  [hygiene] done")
    if offenders:
        report = f"PATH-LENGTH: FAIL ({len(offenders)} paths > 256 characters)"
        report += "".join(f"\n{length}\t{rel}" for length, rel in offenders)
        errors.append(f"path-length: {report[:300]}")
    print(f"  [path-length] {'FAIL' if offenders else 'PASS'}")

    for w in warnings:
        print(f"  WARN {w}")
    if errors:
        print(f"RELEASE-CHECK: FAIL ({len(errors)} error(s))")
        for e in errors:
            print(f"  ERR {e}")
        return 1
    print("RELEASE-CHECK: PASS -- safe to push the public surface")
    return 0


if __name__ == "__main__":
    sys.exit(main())

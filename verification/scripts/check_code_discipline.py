"""Check the repository's executable code-discipline invariants.

The checker is intentionally conservative.  It fails on syntax errors and on
known derived quantities (currently ``MARGIN``/``RHO`` families) assigned from
numeric literals, while reporting the historical codebase's self-test and JSON
coverage as diagnostics.  New proof code can opt into strict coverage with
``--strict``; the normal release gate remains compatible with older archived
scripts that predate the policy.

The scanner itself has no numerical inputs.  ``--selftest`` exercises the AST
rules on tiny in-memory fixtures, so the checker can be tested without writing
an artefact into the repository.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import stat
import re
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
CODE_ROOT = REPO / "codes"
DERIVED_NAMES = frozenset(("MARGIN", "RHO", "RHO_END"))
JSON_MARKERS = (
    "json.dump",
    "json.dumps",
    "result.json",
    "JSON_ARTIFACT",
    "--json",
)


def _relative(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def _is_derived_name(name: str) -> bool:
    return name in DERIVED_NAMES


def _literal_only(node: ast.AST) -> bool:
    """Whether *node* is a container made solely from numeric literals."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, (int, float, complex)) and not isinstance(node.value, bool)
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return bool(node.elts) and all(_literal_only(item) for item in node.elts)
    if isinstance(node, ast.Dict):
        return bool(node.values) and all(
            value is not None and _literal_only(value) for value in node.values
        )
    return False


def _derived_literal_violations(tree: ast.AST) -> list[str]:
    violations: list[str] = []
    for node in ast.walk(tree):
        targets: list[ast.expr] = []
        value: ast.expr | None = None
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
            value = node.value
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
            value = node.value
        if value is None or not _literal_only(value):
            continue
        for target in targets:
            if isinstance(target, ast.Name) and _is_derived_name(target.id):
                violations.append(f"line {node.lineno}: {target.id} assigned from numeric literal")
    return violations


def _has_selftest(tree: ast.AST, source: str) -> bool:
    return bool(
        any(isinstance(node, ast.Assert) for node in ast.walk(tree))
        or re.search(r"def\s+(?:_?selftest|test_[A-Za-z0-9_]+)\s*\(", source)
        or "--selftest" in source
    )


def _has_json_artifact(source: str) -> bool:
    return any(marker in source for marker in JSON_MARKERS)


def _python_files(root: Path):
    """Physical inputs including untracked/ignored code; never hide an I/O error."""
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("invalid or linked code directory")
    with os.scandir(root) as entries:
        for entry in entries:
            path = root / entry.name
            info = entry.stat(follow_symlinks=False)
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("linked code path")
            if stat.S_ISDIR(info.st_mode):
                yield from _python_files(path)
            if path.match("*.py"):
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError("non-file Python input")
                yield path


def analyze(path: Path, raw: bytes):
    # Equivalent to read_text's universal newlines, *after* binding raw bytes.
    source = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    tree = ast.parse(source, filename=str(path))
    return tuple(_derived_literal_violations(tree)), _has_selftest(tree, source), _has_json_artifact(source)


def scan(root: Path = CODE_ROOT, strict: bool = False, *, analysis=analyze) -> dict[str, object]:
    files = sorted(_python_files(root), key=lambda path: path.as_posix())
    parse_errors: list[str] = []
    derived: list[str] = []
    missing_selftest: list[str] = []
    missing_artifact: list[str] = []
    for path in files:
        try:
            violations, has_selftest, has_artifact = analysis(path, path.read_bytes())
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            parse_errors.append(f"{_relative(path)}: {exc}")
            continue
        for item in violations:
            derived.append(f"{_relative(path)}: {item}")
        if not has_selftest:
            missing_selftest.append(_relative(path))
        if not has_artifact:
            missing_artifact.append(_relative(path))
    errors = parse_errors + derived
    if strict:
        errors += [f"{path}: no self-test/assert" for path in missing_selftest]
        errors += [f"{path}: no JSON-artifact marker" for path in missing_artifact]
    return {
        "files": len(files),
        "parse_errors": parse_errors,
        "derived_literal_violations": derived,
        "missing_selftest": missing_selftest,
        "missing_json_artifact": missing_artifact,
        "strict": strict,
        "errors": errors,
    }


def _selftest() -> int:
    bad = ast.parse("MARGIN = 0.00432\nRHO = {1: 2.6}")
    assert len(_derived_literal_violations(bad)) == 2
    good = ast.parse("MARGIN = common.margin_of(mu2)['margin']\nRHO = {x: round(f(x), 1) for x in xs}")
    assert _derived_literal_violations(good) == []
    assert _has_selftest(ast.parse("assert value > 0"), "assert value > 0")
    assert _has_json_artifact("json.dump(result, handle)")
    print("CODE-DISCIPLINE SELFTEST: PASS (literal firewall, self-test and JSON markers)")
    return 0


def main(argv: list[str] | None = None, *, analysis=analyze) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="scan codes (default action)")
    parser.add_argument("--strict", action="store_true", help="fail legacy coverage diagnostics too")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest()
    report = scan(strict=args.strict, analysis=analysis)
    print(
        "CODE-DISCIPLINE: "
        f"{'PASS' if not report['errors'] else 'FAIL'} "
        f"files={report['files']} "
        f"derived={len(report['derived_literal_violations'])} "
        f"missing_selftest={len(report['missing_selftest'])} "
        f"missing_json={len(report['missing_json_artifact'])}"
    )
    for key in ("parse_errors", "derived_literal_violations"):
        for item in report[key]:
            print(f"  ERR {item}")
    if args.strict:
        for key in ("missing_selftest", "missing_json_artifact"):
            for item in report[key]:
                print(f"  ERR {item}")
    else:
        print("  WARN legacy coverage diagnostics are nonblocking; use --strict for new-code enforcement")
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

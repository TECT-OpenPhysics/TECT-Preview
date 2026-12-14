#!/usr/bin/env python3
"""Check evidence prerequisites at handoff; no admission or scientific verdict."""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from typing import Any

from check_research_continuity import (
    EXPECTED_EVIDENCE_AXES, MANIFEST, REPO, repo_path, run_git, sha256,
)

__version__ = "1.0.0"
__first_issued__ = "2026-12-14"
__version_issued__ = "2026-12-14"


# Prerequisites for credit, not a ban on parallel work or an admission decision.
EVIDENCE_ORDER = (
    "MODEL", "RECONSTRUCT", "MAP", "RECOVER", "TRANSFER", "COMPARE", "PREDICT", "TEST"
)


def support_matches(raw: object, expected: object) -> bool:
    # Credit only an existing public source; never read a P0 or metadata file.
    if not isinstance(raw, str) or any(c in raw for c in ("\\", ":", "\x00")):
        return False
    parts = raw.split("/")
    if any(not part or part.startswith(".") or part.casefold() == "internal"
           or part.endswith((" ", ".")) for part in parts):
        return False
    try:
        path = repo_path(raw)
        if not path or path != REPO / raw or path == MANIFEST or not path.is_file():
            return False
        if (REPO / ".git").exists():
            code, _ = run_git(["ls-files", "--error-unmatch", "--", ":(literal)" + raw])
            if code != 0:
                return False
        return sha256(path) == expected
    except (OSError, ValueError, RuntimeError):
        return False


def review_errors(packet: dict[str, Any]) -> list[str]:
    review = packet.get("evidence_review")
    fields = {"supported", "first_open", "reason", "reentry"}
    if not isinstance(review, dict) or set(review) != fields:
        return ["evidence_review requires supported, first_open, reason and reentry"]
    prior = review["supported"]
    if not isinstance(prior, list) or len(prior) > len(EVIDENCE_ORDER):
        return ["evidence_review.supported must be a bounded ordered list"]
    errors = []
    for field in ("reason", "reentry"):
        if not isinstance(review[field], str) or not review[field].strip():
            errors.append(f"empty evidence_review.{field}")
    for step, ref in zip(EVIDENCE_ORDER, prior):
        if not isinstance(ref, dict) or set(ref) != {"step", "path", "sha256", "scope"}:
            errors.append(f"{step}: malformed evidence reference")
            continue
        if ref["step"] != step:
            errors.append(f"evidence gap or misordering: expected {step}")
        if not isinstance(ref["scope"], str) or not ref["scope"].strip():
            errors.append(f"{step}: missing support scope")
        if not support_matches(ref["path"], ref["sha256"]):
            errors.append(f"{step}: invalid path or changed evidence")

    expected = (*EVIDENCE_ORDER, "END")[len(prior)]
    if review["first_open"] != expected:
        errors.append(f"first_open must be {expected} for this evidence prefix")
    roles = packet.get("data_roles")
    if not isinstance(roles, list) or not roles or not all(
        isinstance(role, str) and role in EXPECTED_EVIDENCE_AXES["data_role"] for role in roles
    ):
        return errors + ["invalid evidence data roles"]
    if len(prior) > EVIDENCE_ORDER.index("RECOVER") and (
        "RETROSPECTIVE" not in roles
        or packet.get("physical_scope") != "IDENTIFIED"
        or packet.get("evidence_layer") not in ("L3_PHYSICAL_IDENTITY", "L4_EMPIRICAL_VALIDATION")
    ):
        errors.append("recovery credit requires an identified model and retrospective evidence")
    if expected in {"TEST", "END"} and "PROSPECTIVE" not in roles:
        errors.append("distinctive prediction requires a prospective data role")
    if expected == "END" and (
        packet.get("evidence_layer") != "L4_EMPIRICAL_VALIDATION"
        or packet.get("physical_scope") != "IDENTIFIED"
    ):
        errors.append("an empirical test requires identified physical scope and L4")
    return errors


def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get("current_work_packet"), dict):
        return ["missing current work packet"]
    steps = data.get("resume_algorithm")
    if not isinstance(steps, list) or not any("evidence_review" in str(s) for s in steps):
        return ["resume procedure omits evidence review"]
    return review_errors(data["current_work_packet"])


def self_test(data):
    if not __debug__:
        raise RuntimeError("Self-test requires assertions")
    rejected = 0
    for change in ({"current_work_packet": {}}, {"resume_algorithm": []}):
        assert validate({**data, **change})
        rejected += 1
    # Synthetic pointers exercise mechanics only; this policy is not evidence.
    fixture = "governance/research-continuity.md"
    source = REPO / fixture
    text = source.read_text(encoding="utf-8")
    assert re.findall(r"^\| `([A-Z]+)` \|", text.split("### Evidence review\n")[1]
                      .split("\n## 7.")[0], re.M) == list(EVIDENCE_ORDER)
    packet = copy.deepcopy(data["current_work_packet"])
    review = packet["evidence_review"]
    digest = sha256(source)
    packet.update(data_roles=["RETROSPECTIVE", "PROSPECTIVE"], physical_scope="IDENTIFIED",
                  evidence_layer="L4_EMPIRICAL_VALIDATION")
    refs = [dict(step=step, path=fixture, sha256=digest, scope="fixture only")
            for step in EVIDENCE_ORDER]
    for count, step in enumerate((*EVIDENCE_ORDER, "END")):
        review.update(supported=refs[:count], first_open=step)
        assert not review_errors(packet), step
    for change in (
        {"data_roles": ["RETROSPECTIVE", "CALIBRATION"]},
        {"data_roles": ["PROSPECTIVE"]}, {"data_roles": [{}]},
        {"physical_scope": "MODEL"}, {"evidence_layer": "L3_PHYSICAL_IDENTITY"},
    ):
        assert review_errors({**packet, **change}), change
        rejected += 1
    for unsafe in ("internal", ".git/config", "../outside", "claims/../" + fixture):
        assert not support_matches(unsafe, digest)
        rejected += 1
    for change in (
        {"first_open": "COMPARE"},
        {"supported": refs[::-1]},
        {"supported": refs[:2] + refs[3:], "first_open": "TEST"},
        {"supported": [dict(refs[0], sha256="0" * 64)], "first_open": "RECONSTRUCT"},
        {"supported": [dict(refs[0], scope="")], "first_open": "RECONSTRUCT"},
        {"supported": [], "first_open": "MAP"},
        {"reason": "  "}, {"reentry": ""}, {"supported": None},
    ):
        assert review_errors({**packet, "evidence_review": {**review, **change}}), change
        rejected += 1
    review.update(supported=refs[:4], first_open="TRANSFER")
    for change in ({"data_roles": ["THEORY"]}, {"evidence_layer": "L2_MODEL_CONSISTENCY"}):
        assert review_errors({**packet, **change}), change
        rejected += 1
    print(f"EVIDENCE-REVIEW SELFTEST: PASS ({rejected} hostile cases rejected)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    opts = parser.parse_args()
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        errors = validate(data)
    except (OSError, ValueError) as exc:
        errors = [str(exc)]
    if errors:
        print("EVIDENCE-REVIEW: FAIL - " + "; ".join(errors))
        return 1
    if opts.self_test:
        self_test(data)
    review = data["current_work_packet"]["evidence_review"]
    print(f"EVIDENCE-REVIEW: PASS (structure only; first_open={review['first_open']})")
    print(f"  Basis: {review['reason']}")
    print(f"  Re-entry: {review['reentry']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

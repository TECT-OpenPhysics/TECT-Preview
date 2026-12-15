"""Adversarial controls for a non-authoritative read-only history view."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import pytest


REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "verification" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import evidence_lifecycle as reader


def graph():
    ids = ("task:A", "task:B", "claim:X", "claim:Y", "result:R", "result:Unknown",
           "negative:NG", "exploration:P")
    links = (("task:A", "advances", "claim:X"), ("task:B", "advances", "claim:Y"),
             ("claim:X", "depends_on", "claim:Y"), ("claim:Y", "assumes", "claim:X"),
             ("exploration:P", "records_task", "task:A"),
             ("exploration:P", "references_negative", "negative:NG"),
             ("exploration:P", "references_result", "result:R"))
    tasks = [{"id": k, "status_normalized": "in_progress"} for k in ("A", "B")]
    return {
        "graph": {"nodes": [{"id": k} for k in ids], "edges": [
            {"from": a, "to": b, "relation": r, "basis": "fixture"} for a, r, b in links]},
        "live_tasks": tasks, "all_tasks": tasks, "open_gate_index": [],
        "negative_records": [{"tag": "NG", "detail": {"failure_mode": "missing scale"}}],
        "proof_explorations": [{"id": "P", "verdict": "failed", "next_action": "new scale",
                                "evidence_refs": ["tmp/x#proof"]}],
    }


def test_shared_cycle_parked_failed_and_unresolved_are_retained():
    data = graph()
    view = reader.View(data, [{"id": "D", "task_id": "A", "route_decision": "PARK_OR_BLOCK"}])
    assert view.describe("task:A")["last_task_route"] == "PARK_OR_BLOCK"
    assert view.describe("task:A")["work"] == "in_progress"
    shared = view.describe("claim:X")
    assert shared["reachable_roots"] == ["task:A", "task:B"]
    assert shared["joint_review_examples"] == ["claim:Y"]
    result = view.describe("result:R")
    assert result["path_examples"] == [
        ["task:A", "records_task", "exploration:P", "references_result", "result:R"]]
    assert result["reference_examples"][0]["role"] == "reference_only"
    assert view.search("SCALE") == ["exploration:P", "negative:NG"]
    assert view.describe("negative:NG")["record"]["detail"]["failure_mode"] == "missing scale"
    assert view.describe("result:Unknown")["use_hint"] == "UNKNOWN"
    assert view.describe("result:Unknown")["preservation"] == "KEEP_IN_PLACE"
    with pytest.raises(ValueError, match="unresolved ID"):
        view.describe("result:Missing")
    data["graph"]["nodes"].pop()
    with pytest.raises(ValueError, match="unresolved graph"):
        reader.View(data, [])


def test_actual_history_retains_indirect_links_and_failure_search():
    _, view, _ = reader.load(REPO)
    earlier = "exploration:EXP-001884"
    later = "exploration:EXP-001885"
    assert (earlier, "continues") in view.out[later]
    assert ("result:R-604", "references_result") in view.out[earlier]
    assert view.describe("result:R-604")["preservation"] == "KEEP_IN_PLACE"
    assert "negative:NG-2026-12-14-STATE003-FINITE-SAMPLES" in view.search("finite-samples")


@pytest.fixture
def portable(tmp_path, monkeypatch):
    source, target = "archive/portable-evidence/x", "tmp/x"
    manifest = json.dumps({"version": 1, "files": [
        {"source": source, "target": target, "sha256": hashlib.sha256(b"ok").hexdigest()}]}).encode()
    for name in ("portable_evidence.py", "proof_evidence_map_io.py", "build_proof_evidence_map.py"):
        path = tmp_path / "verification" / "scripts" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")
    for name in (source, target):
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_bytes(b"ok")
    (tmp_path / reader.MANIFEST).write_bytes(manifest)
    monkeypatch.setattr(reader.subprocess, "check_output",
                        lambda cmd, **kw: manifest if "cat-file" in cmd else b"base\ntree\n")
    data = graph()
    monkeypatch.setattr(reader, "REPO", tmp_path)
    monkeypatch.setattr(reader, "load", lambda repo: (data, reader.View(data, []), {}))
    return data


def test_portable_comparison_reopens_on_new_scope_citation_or_tool(portable, capsys, tmp_path):
    assert reader.main(["--portable"]) == 0
    token = json.loads(capsys.readouterr().out)["portable"]["comparison_sha256"]
    compare = ["--portable", "--compare", token]
    assert reader.main(compare) == 0
    assert reader.main(compare + ["--assumptions", "new use"]) == 1
    edges = portable["graph"]["edges"]
    edges.append({"from": "claim:Y", "to": "result:R", "relation": "depends_on", "basis": "new"})
    assert reader.main(compare) == 1
    edges.pop()
    assert reader.main(compare) == 0
    (tmp_path / "verification/scripts/portable_evidence.py").write_bytes(b"changed")
    assert reader.main(compare) == 1


def test_missing_conflicting_or_untrusted_recovery_never_writes(portable, tmp_path):
    target = tmp_path / "tmp/x"
    target.write_bytes(b"no")
    assert reader.main(["--portable"]) == 1
    assert target.read_bytes() == b"no"
    target.unlink()
    assert reader.main(["--portable"]) == 1
    assert not target.exists()
    target.write_bytes(b"ok")
    (tmp_path / reader.MANIFEST).write_bytes(b"{}")
    assert reader.main(["--portable"]) == 1
    with pytest.raises(ValueError, match="invalid input"):
        reader.raw(tmp_path, "tmp/../x")

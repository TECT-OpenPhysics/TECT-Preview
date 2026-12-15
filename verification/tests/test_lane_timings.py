"""Trace parity and pure consumer-side grouping; no host or network calls."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_lane_contract import case, lc
import lane_timings as clock


def test_overlaps_and_failure(case, monkeypatch, capsys):
    assert clock.covered([(9, 11), (2, 8), (3, 5), (7, 9), (20, 25)]) == 14
    missing = case.root.parent / "not-a-checkout"
    with clock.capture(missing, "test", True):
        pass
    assert not missing.exists()
    with clock.capture(case.root, "test", False):
        with clock.stage("not_recorded"):
            pass
    folder = case.ctl.home / "timings"
    assert not folder.exists()
    with pytest.raises(RuntimeError, match="reader"):
        with clock.capture(case.root, "test", True):
            with clock.stage("reader"):
                raise RuntimeError("reader")
    trace = json.loads(next(folder.glob("*.json")).read_bytes())
    assert 0 < trace["covered_ns"] <= trace["elapsed_ns"]
    assert trace["spans"][0]["returned"] is False
    import lane_control
    monkeypatch.setattr(lane_control, "save", lambda *_: (_ for _ in ()).throw(PermissionError()))
    with pytest.raises(ValueError, match="gate"):
        with clock.capture(case.root, "test", True):
            raise ValueError("gate")
    assert "Timing unavailable" in capsys.readouterr().err


def test_preview_no_reuse():
    request = dict(action="preview", host="h", access="a", tool="t", policy="p", scope="s",
                   generation="g", barrier="b", waiting_before_capture=True)
    rows = [dict(request, id=str(i)) for i in range(10)]
    assert clock.preview_batches(rows) == [[str(i) for i in range(10)]]
    for field in set(request) - {"action"}:
        other = dict(request, id="z")
        other[field] = False if field == "waiting_before_capture" else "changed"
        assert clock.preview_batches([rows[0], other]) == [["0"], ["z"]]
    for bad in ("close", "register", "apply", "restore"):
        with pytest.raises(ValueError):
            clock.preview_batches([dict(request, action=bad, id="1")])
    with pytest.raises(ValueError):
        clock.preview_batches([rows[0]] * 2)
    assert clock.preview_batches([dict(id=k, action="preview") for k in "ab"]) == [["a"], ["b"]]


def test_traced_promotion_with_real_gates(case):
    writer = case.lane("a")
    key = case.ctl.submit("a", case.checkpoint(writer), case.permit("a", "result.txt"))["id"]
    with clock.capture(case.root, "promote", True) as report:
        receipt = case.ctl.promote(key)
    assert report["head"] == receipt["canonical_head"]
    assert "timings" not in receipt and receipt["push_verified"] is False
    spans = {s["stage"]: s for s in report["spans"]}
    assert {"prepare", "release_check.py", "verify_note_pdfs.py",
            "pre", "post", "receipt", "fast_forward", "final_recheck"} <= spans.keys()
    assert spans["pre"]["end_ns"] <= spans["release_check.py"]["start_ns"]
    assert spans["post"]["start_ns"] >= spans["verify_note_pdfs.py"]["end_ns"]
    for root in ("canonical", "candidate"):
        assert spans["pre"]["roots"][root]["files"] == spans["post"]["roots"][root]["files"]
    assert report["covered_ns"] < report["elapsed_ns"]

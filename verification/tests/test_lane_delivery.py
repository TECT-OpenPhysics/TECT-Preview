"""Read back an exact local bare destination, never an external research remote."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_lane_contract import case, lc
import lane_delivery as delivery


def integrated(case):
    lane = case.lane("a")
    grant = case.permit("a", "result.txt")
    req = case.ctl.submit("a", case.checkpoint(lane), grant)
    key = req["id"]
    target = case.root.parent / "target.git"
    lc.git(case.root, "init", "--bare", str(target))
    lc.git(case.root, "remote", "add", "tect", target.as_posix())
    lc.save(case.ctl.home / "deployment.json",
            dict(canonical_repo=str(case.root), remote="tect", remote_branch="main",
                 remote_url=target.as_posix()))
    lc.git(case.root, "push", "tect", "main")
    case.ctl.promote(key)
    return key, req, target


def test_delivery_recovery_and_drift(case, monkeypatch):
    key, req, target = integrated(case)
    ctl = case.ctl
    original = (ctl.home / "receipts" / (key + ".json")).read_bytes()
    assert delivery.observe(ctl, key, "tect")["status"] == "MISMATCH"
    lc.git(ctl.root, "push", "tect", "main")
    matched = delivery.observe(ctl, key, "tect")
    assert matched["status"] == "MATCH" and matched["observed_head"] == req["head"]
    assert target.as_posix() not in json.dumps(matched)
    assert delivery._publish(ctl, matched) == matched
    with pytest.raises(ValueError, match="collision"):
        delivery._publish(ctl, dict(matched, status="UNVERIFIED"))
    # A different tip invalidates current confirmation, not the prior observation.
    lc.git(target, "update-ref", delivery.REF, req["base"])
    assert delivery.observe(ctl, key, "tect")["status"] == "MISMATCH"
    with monkeypatch.context() as patch:
        patch.setattr(delivery, "_read_tip", lambda *_: None)
        assert delivery.observe(ctl, key, "tect")["status"] == "UNVERIFIED"
    assert len(list((ctl.home / "deliveries" / key).glob("*.json"))) == 4
    assert (ctl.home / "receipts" / (key + ".json")).read_bytes() == original
    # Multiple or different push URLs are not covered by fetch confirmation.
    for url in ("other", target.as_posix()):
        lc.git(ctl.root, "config", "--add", "remote.tect.pushurl", url)
        with pytest.raises(ValueError, match="endpoint"):
            delivery.observe(ctl, key, "tect")


def test_fail_closed_on_bad_binding(case, monkeypatch):
    key, req, _ = integrated(case)
    ctl = case.ctl
    for kind, mutation in (("receipts", dict(state="superseded")),
                           ("validated", dict(request_sha256="0" * 64)),
                           ("requests", dict(tree="f" * 40))):
        path = ctl.home / kind / (key + ".json")
        original = lc.read(path)
        lc.save(path, dict(original, **mutation))
        with pytest.raises(ValueError):
            delivery.observe(ctl, key, "tect")
        lc.save(path, original)

    def race(*_):
        queue = ctl.root / "internal/commit-queue"
        queue.mkdir(exist_ok=True)
        with lc.lock(ctl.home / "locks/controller.lock"):
            lc.save(queue / "pending.json", {})
        return req["head"]

    monkeypatch.setattr(delivery, "_read_tip", race)
    with pytest.raises(ValueError, match="queue"):
        delivery.observe(ctl, key, "tect")
    assert not (ctl.home / "deliveries" / key).exists()


def test_ambiguous_readback_and_timeout(tmp_path, monkeypatch):
    row = "f" * 40 + "\trefs/heads/main"
    with monkeypatch.context() as patch:
        for lines in ([], [row, row], [row + "2"], ["bad\trefs/heads/main"]):
            patch.setattr(delivery, "_remote", lambda *_: lines)
            assert delivery._read_tip(tmp_path, "tect") is None

    def timeout(*a, **kw):
        raise subprocess.TimeoutExpired("private", 1)

    monkeypatch.setattr(subprocess, "run", timeout)
    assert delivery._read_tip(tmp_path, "tect") is None

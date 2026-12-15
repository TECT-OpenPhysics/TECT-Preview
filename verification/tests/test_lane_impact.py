"""Operational regressions: disposable Git repositories and independent oracles."""
import concurrent.futures
import hashlib
import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_lane_contract import case, fixtures, lc, scope


def cli(case, *args):
    return subprocess.run([sys.executable, "-B", str(fixtures.SCRIPT), "--root",
                           str(case.root), *args], capture_output=True, timeout=60)


def proposal(case, lane, path, **extra):
    return dict(scope(case, [path], lane=lane), **extra)


def test_collision_before_work(case):
    for name in ("a", "b", "c"):
        case.lane(name)
    case.permit("a", "source.txt")
    before = case.ctl.db.read_bytes()
    with pytest.raises(ValueError, match="conflict"):
        case.permit("b", "source.txt")
    assert case.ctl.db.read_bytes() == before
    case.permit("c", "unrelated.txt")


def test_alias_prefix_shared_reader_and_ledger(case):
    for name in ("a", "b"):
        case.lane(name)
    case.permit("a", "notes/File", "child/x", "catalog/INDEX.md", "explorations/log.jsonl")
    for alias in ("notes/file", "NOTES/FILE/x", "child", "CATALOG/INDEX.md",
                  "explorations/log.jsonl"):
        with pytest.raises(ValueError, match="conflict"):
            case.permit("b", alias)
    before = case.ctl.db.read_bytes()
    spec = proposal(case, "b", "notes/file")
    path = case.root.parent / "request.json"
    lc.save(path, spec)
    result = cli(case, "preflight", "--lane", "b", "--scope", str(path))
    assert result.returncode == 2
    assert json.loads(result.stdout)["conflicts"] == [["a", "notes/file"]]
    assert before == case.ctl.db.read_bytes()
    grant = case.ctl.authorize("b", proposal(case, "b", "catalog/INDEX.md", task="fixture"))
    assert grant["impact"]["shared_readers"] == [("a", "catalog/INDEX.md")]
    assert grant["impact"]["similar_goals"] == ["a"]


def test_simultaneous_conflict_under_controller_lock(case):
    commands = []
    barrier = threading.Barrier(2)
    for lane in ("a", "b"):
        case.lane(lane)
        path = case.root.parent / (lane + ".json")
        lc.save(path, proposal(case, lane, "same.txt"))
        commands.append(("authorize", "--lane", lane, "--scope", str(path)))

    def admit(command):
        barrier.wait(timeout=30)
        return cli(case, *command)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(admit, commands))
    assert sorted(result.returncode for result in results) == [0, 2]
    for cmd, result in zip(commands, results):
        if result.returncode:
            # Re-read, then test refusal again outside transient lock contention.
            assert sum("authorization" in row for row in case.ctl.registry()["lanes"].values()) == 1
            assert b"conflict" in cli(case, *cmd).stderr


def test_pause_and_reopen_do_not_reuse_retired_grants(case):
    a = case.lane("a")
    case.lane("b")
    grant = case.permit("a", "result.txt")
    ctl = case.ctl
    req = ctl.submit("a", case.checkpoint(a), grant)
    key = req["id"]
    assert cli(case, "transition", "--lane", "a", "--event", "pause",
               "--reason", "owner hold").returncode == 0
    assert not ctl.tick()["actions"] and ctl.pending("a") == {key}
    with pytest.raises(ValueError, match="not ready"):
        ctl.checked(key)
    with pytest.raises(ValueError, match="conflict"):
        case.permit("b", "result.txt")
    with pytest.raises(ValueError, match="outstanding"):
        ctl.transition("a", "complete", "not integrated")
    ctl.transition("a", "resume", "verified")
    assert ctl.promote(key)["canonical_head"] == req["head"]
    assert ctl.receipt(key)["request"] == key
    assert "authorization" not in ctl.registry()["lanes"]["a"]
    unused = case.permit("a", "next.txt")
    ctl.transition("a", "complete", "no pending work")
    ctl.transition("a", "freeze", "preserve history")
    with pytest.raises(ValueError, match="not ready"):
        case.permit("a", "next.txt")
    ctl.transition("a", "reopen", "new task")
    assert case.permit("a", "next.txt") != unused
    with pytest.raises(ValueError, match="superseded"):
        ctl.authorization("a", unused)
    assert ctl.request(key) == req


def test_declared_graph_frozen_dependency_and_authority(case):
    ctl = case.ctl
    for name in ("a", "b", "c", "d"):
        case.lane(name)
    case.permit("a", "a.txt")
    for lane, parent in (("b", "a"), ("c", "b")):
        ctl.authorize(lane, proposal(case, lane, lane + ".txt", depends_on=[parent]))
    for deps in (["c"], ["a"], ["outside"], ["b", "b"]):
        with pytest.raises(ValueError):
            ctl.authorize("a", proposal(case, "a", "a.txt", depends_on=deps))
    case.permit("d", "d.txt")
    ctl.transition("b", "complete", "finished")
    ctl.transition("b", "freeze", "historical")
    assert ctl.preflight("c", proposal(case, "c", "c.txt", depends_on=["b"]))[1]["revisit"] == ["b"]
    result = cli(case, "impact", "--changed", "A.TXT")
    report = json.loads(result.stdout)
    assert report["authority"] == "none" and report["coverage"] == "declared-only"
    assert [item["lane"] for item in report["affected"]] == ["a", "b", "c"]
    assert report["affected"][1]["phase"] == "frozen"
    assert ctl.affected([], ["unknown.txt"])["affected"] == []


def test_input_impact_does_not_read_unrelated_workspaces(case, monkeypatch):
    for lane in ("a", "b", "c"):
        case.lane(lane)
    pin = {"repo": str(case.root), "path": "source.txt", "role": "reference_only",
           "sha256": hashlib.sha256((case.root / "source.txt").read_bytes()).hexdigest(),
           "commit": lc.commit(case.root, "HEAD")}
    case.permit("a", "source.txt")
    case.ctl.authorize("b", proposal(case, "b", "derived", inputs=[pin]))
    case.ctl.authorize("c", proposal(case, "c", "next", depends_on=["b"]))
    monkeypatch.setattr(lc.contract, "check_inputs", lambda *_: pytest.fail("unexpected Git walk"))
    assert [x["lane"] for x in case.ctl.affected(["a"], [])["affected"]] == ["a", "b", "c"]
    assert [x["lane"] for x in case.ctl.affected([], ["source.txt"])["affected"]] == ["a", "b", "c"]
    bad = case.ctl.registry()["lanes"]["a"]["authorization"]
    lc.save(case.ctl.home / "contracts" / (bad + ".json"), {})
    with pytest.raises(ValueError, match="active scope"):
        case.ctl.affected(["b"], [])


def test_paused_then_resumed_during_validation_needs_fresh_check(case, monkeypatch):
    a = case.lane("a")
    ctl = case.ctl
    req = ctl.submit("a", case.checkpoint(a), case.permit("a", "result.txt"))
    validate = ctl.validation

    def interrupt(*args, **kwargs):
        validate(*args, **kwargs)
        ctl.transition("a", "pause", "review")
        ctl.transition("a", "resume", "reviewed")

    monkeypatch.setattr(ctl, "validation", interrupt)
    with pytest.raises(ValueError, match="Checkpoint changed"):
        ctl.promote(req["id"])
    assert lc.commit(case.root, "HEAD") == req["base"]
    assert ctl.checked(req["id"]) == req


def test_replay_writer_cannot_double_book(case):
    a = case.lane("a")
    case.lane("replay")
    req = case.ctl.submit("a", case.checkpoint(a), case.permit("a", "result.txt"))
    case.permit("a", "result.txt", replaces=req["id"], writer="replay")
    with pytest.raises(ValueError, match="conflict"):
        case.permit("replay", "unrelated")
    with pytest.raises(ValueError, match="reserved"):
        case.ctl.transition("replay", "pause", "reserved elsewhere")


@pytest.mark.parametrize("count", [1, 10, 100, 1000])
def test_scaling_vs_fixed_point_oracle(tmp_path, monkeypatch, count):
    """Unrelated, frozen and all-dependent are distinct workloads."""
    lanes, by_key, opened = {}, {}, []
    ctl = object.__new__(lc.Controller)
    ctl.root, ctl.home = tmp_path, tmp_path / "internal"

    def fetch(path):
        opened.append(path.stem)
        return by_key[path.stem]

    monkeypatch.setattr(lc, "read", fetch)
    names = ["task-" + str(i) for i in range(count)]
    for i, name in enumerate(names):
        body = {"lane": name, "thread": name, "writer": {"lane": name},
                "scope": {"paths": [name + ".txt"], "inputs": [], "task": name,
                          "question": name, "base": "base"}}
        key = lc.digest(body)
        by_key[key] = body
        lanes[name] = {"role": "proof", "thread": name, "external": False,
                       "workspace": str(tmp_path / name), "authorization": key}
    data = {"lanes": lanes}
    index = ctl.index(data, "base")
    assert len(opened) == count and set(opened) == set(by_key)
    assert index.affected([], ["TASK-0.txt"]) == [names[0]]
    for i, name in enumerate(names[1:], 1):
        row = lanes[name]
        row["phase"] = "frozen"
        row["previous_contract"] = row.pop("authorization")
        row["selectors"] = {"paths": [name + ".txt"], "inputs": []}
        assert row["previous_contract"] in by_key
    opened.clear()
    assert ctl.index(data, "base").affected([names[0]], []) == [names[0]]
    assert opened == [lanes[names[0]]["authorization"]]
    # Chain, disconnected component, and fan-out. The oracle propagates marks
    # in simultaneous rounds, independently of the controller's DFS.
    for i, name in enumerate(names[1:], 1):
        lanes[name]["lineage"] = [] if i % 7 == 0 else [names[(i - 1) // 2]]
    expected = {names[0]}
    while True:
        more = {name for name in names if expected.intersection(lanes[name].get("lineage", []))}
        if more <= expected:
            break
        expected.update(more)
    assert ctl.index(data, "base").affected([], ["task-0.txt"]) == sorted(expected)
    for i, name in enumerate(names[1:], 1):
        lanes[name]["lineage"] = [names[i - 1]]
    assert ctl.index(data, "base").affected([names[0]], []) == sorted(names)
    assert len(opened) == 3


def test_deactivated_selectors_and_external_refs_are_local_only(tmp_path):
    external = tmp_path / "offline"
    lanes = {"peer": {"external": True, "repo": str(external)},
             "reader": {"external": False, "workspace": None, "phase": "frozen",
                        "selectors": {"paths": ["old.txt"],
                                      "inputs": [{"repo": str(external), "path": "source.txt"}]}}}
    index = lc.impact.Index(tmp_path, lanes, {}, "base")
    assert index.affected(["peer"], []) == ["peer", "reader"]
    assert index.affected([], ["source.txt"]) == []
    assert index.affected([], ["old.txt"]) == ["reader"]
    assert not external.exists()


def test_interrupted_integration_does_not_lose_receipt_to_late_lane(case, monkeypatch):
    a = case.lane("a")
    ctl = case.ctl
    first = ctl.submit("a", case.checkpoint(a), case.permit("a", "result.txt"))

    def interrupt(*args):
        raise InterruptedError("crash before receipt")

    with monkeypatch.context() as temporary:
        temporary.setattr(ctl, "receipt", interrupt)
        with pytest.raises(InterruptedError):
            ctl.promote(first["id"])
    c = case.lane("c")
    later = ctl.submit("c", case.checkpoint(c, "third.txt"), case.permit("c", "third.txt"))
    restarted = lc.Controller(case.root)
    with pytest.raises(ValueError, match="RECONCILE_RECEIPT"):
        restarted.promote(later["id"])
    assert lc.commit(case.root, "HEAD") == first["head"]
    assert restarted.receipt(first["id"])["canonical_head"] == first["head"]
    assert restarted.promote(later["id"])["canonical_head"] == later["head"]
    assert restarted.receipt(first["id"])["canonical_head"] == first["head"]

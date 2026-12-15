"""Regression boundaries for single-pass proof-map projection (SVA-003)."""

import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "verification" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import build_proof_evidence_map as builder  # noqa: E402
import proof_evidence_map_io as map_io  # noqa: E402


def test_event_links_keep_precedence_order_and_threshold(monkeypatch):
    short, first, other = "a" * 11, "b" * 12, "c" * 12
    notes = [f"dir/{short}.tex.txt", f"{first}.tex.txt", f"{other}.md"]
    events = [
        {"id": "z", "notes": notes, "result_ids": ["R-2"], "negative_results": ["x", "y"]},
        {"id": "a", "notes": notes[-1:], "negative_results": ["y", "y"]},
        {"id": "b"},
    ]
    detail = {"proof_anchor": f"{short} {other} {first}"}
    results = [{"id": key, "normalized_detail": detail} for key in ("R-2", "R-1")]
    results.append({"id": "R-3", "normalized_detail": {"proof_anchor": short}})
    normalize = Mock(wraps=builder._note_stem)
    monkeypatch.setattr(builder, "_note_stem", normalize)
    builder.attach_result_event_links(results, events, {"y"})
    assert normalize.call_count == sum(len(event.get("notes", [])) for event in events)
    assert events[0]["result_link_basis"] == {
        "R-1": f"proof_anchor_note:{first}", "R-2": "explicit_result_id"
    }
    assert events[1]["result_link_basis"] == {
        key: f"proof_anchor_note:{other}" for key in ("R-1", "R-2")
    }
    for event in events[:2]:
        assert event["linked_result_ids"] == ["R-1", "R-2"]
    for result in results[:2]:
        assert result["accepted_event_ids"] == ["z", "a"]
        assert result["co_recorded_negative_tags"] == ["y"]
    assert results[2]["accepted_event_ids"] == []
    assert events[2] == {"id": "b"}


@pytest.fixture
def projection(tmp_path, monkeypatch):
    data = {
        "schema": "fixture", "generator": {}, "graph": {"nodes": [], "edges": []},
        "coverage": dict.fromkeys(("status_cards", "reusable_results", "negative_records",
                                   "proof_explorations", "accepted_events", "tasks"), 0),
        **{kind: [] for kind in map_io.LIST_KINDS},
    }
    monkeypatch.setattr(builder, "REPO", tmp_path)
    monkeypatch.setattr(builder, "OUT_MD", tmp_path / "map.md")
    monkeypatch.setattr(builder, "OUT_JSON", tmp_path / map_io.INDEX_NAME)
    monkeypatch.setattr(builder, "OUT_SHARD_DIR", tmp_path / map_io.SHARD_DIR_NAME)
    monkeypatch.setattr(builder, "self_test", lambda: None)
    monkeypatch.setattr(builder, "build_data", lambda: data)
    monkeypatch.setattr(builder, "render_markdown", lambda _: "fixture\n")
    monkeypatch.setattr(sys, "argv", ["builder"])
    return data


def test_one_construction_one_comparison_and_no_mutation(projection, monkeypatch):
    index, shards = map_io.build_index_and_shards(projection)
    machine = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
    assert builder.build_outputs() == ("fixture\n", machine, projection)
    construct = Mock(wraps=map_io.build_index_and_shards)
    monkeypatch.setattr(builder, "build_index_and_shards", construct)
    assert builder.main() == 0
    construct.assert_called_once_with(projection)
    expected = {builder.OUT_MD: "fixture\n", builder.OUT_JSON: machine}
    expected.update({builder.REPO / name: text for name, text in shards.items()})
    assert {path: path.read_bytes() for path in expected} == {
        path: text.encode("utf-8") for path, text in expected.items()
    }
    assert map_io.load_map(builder.REPO) == projection
    construct.reset_mock()
    reads = []
    read_text = Path.read_text

    def counted(path, *args, **kwargs):
        reads.append(path)
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", counted)
    monkeypatch.setattr(sys, "argv", ["builder", "--check"])
    assert builder.main() == 0
    construct.assert_called_once_with(projection)
    assert sorted(reads) == sorted(expected)


def test_missing_changed_and_obsolete_all_reported(projection, monkeypatch, capsys):
    assert builder.main() == 0
    missing, changed = sorted(builder.OUT_SHARD_DIR.glob("*.json"))[:2]
    extra = builder.OUT_SHARD_DIR / "obsolete.json"
    missing.unlink()
    changed.write_bytes(b"{}")
    extra.write_bytes(b"{}")
    monkeypatch.setattr(sys, "argv", ["builder", "--check"])
    assert builder.main() == 1
    report = capsys.readouterr().out
    assert "FAIL (3 stale)" in report
    for path in (missing, changed, extra):
        assert report.count(f"  stale: {path.relative_to(builder.REPO).as_posix()}\n") == 1
    assert not missing.exists() and changed.read_bytes() == extra.read_bytes() == b"{}"


@pytest.mark.parametrize("defect", ["duplicate", "missing", "count"])
def test_invalid_shard_set_refused_before_writes(projection, monkeypatch, defect):
    index, shards = map_io.build_index_and_shards(projection)
    if defect == "duplicate":
        index["shards"].append(index["shards"][0])
        index["shard_count"] += 1
    elif defect == "missing":
        shards.popitem()
    else:
        index["shard_count"] += 1
    monkeypatch.setattr(builder, "build_index_and_shards", lambda _: (index, shards))
    assert builder.main() == 1
    assert not builder.OUT_MD.exists() and not builder.OUT_JSON.exists()
    assert not builder.OUT_SHARD_DIR.exists()

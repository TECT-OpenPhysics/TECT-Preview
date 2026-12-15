"""Only synthetic local fixtures. None of these decisions permits cleanup."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shared_ownership as reader


def git(root, *args):
    return subprocess.check_output(["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false",
                                    "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                                    *args], cwd=root)


def make(root, source=None):
    root.mkdir()
    git(root, "init", "-q")
    (root / ".gitignore").write_bytes(b"ignored\n")
    if source:
        os.link(source, root / "sample")
    else:
        (root / "sample").write_bytes(b"private-payload")
    git(root, "add", "--", ".gitignore", "sample")
    git(root, "commit", "-qm", "fixture")
    return root


def test_independent_overlap_hardlinks_and_no_disclosure(tmp_path, capsys):
    a = make(tmp_path / "private-root")
    assert reader.survey([("A", a)], ["sample"])["decision"] == "OBSERVED_ONLY"
    b = make(tmp_path / "second", a / "sample")
    c = make(tmp_path / "third")
    before = [(p / ".git/index").read_bytes() for p in (a, b, c)]
    assert reader.main(["--repo", "A", str(a), "--repo", "B", str(b),
                        "--repo", "C", str(c), "--path", "sample"]) == 1
    text = capsys.readouterr().out
    assert not any(secret in text for secret in ("private-root", "private-payload", "sample"))
    report = json.loads(text)
    assert report["same_file"] == [[["A", 1], ["B", 1]]]
    assert report["same_bytes"] == [[["A", 1], ["B", 1], ["C", 1]]]
    assert report["decision"] == "HOLD" and not report["cleanup_authorized"]
    assert before == [(p / ".git/index").read_bytes() for p in (a, b, c)]


def test_dirty_ignored_missing_and_index_only_reference(tmp_path):
    root = make(tmp_path / "repo")
    for name in ("ignored", "unknown", "sample", "new"):
        (root / name).write_bytes(b"changed")
    (root / "note").write_bytes(b"see sample")
    git(root, "add", "--", "note", "new")
    report = reader.survey([("A", root)], ["sample", "ignored", "unknown", "new", "missing"])
    project = report["repositories"][0]
    assert [row["state"] for row in project["files"]] == [
        "dirty", "ignored", "untracked", "index_changed", "absent"]
    assert project["index_reference_files"] > project["head_reference_files"]
    assert "possible_reference" in report["reasons"]
    assert report["decision"] == "HOLD"


def test_gitlink_and_descendants_are_opaque(tmp_path, monkeypatch):
    root = make(tmp_path / "repo")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    git(root, "update-index", "--add", "--cacheinfo", f"160000,{head},child")
    monkeypatch.setattr(reader, "workfile", lambda *_: pytest.fail("looked inside gitlink"))
    report = reader.survey([("A", root)], ["child", "child/item"])
    assert report["reasons"] == ["opaque_gitlink"]
    assert [r["state"] for r in report["repositories"][0]["files"]] == ["opaque_gitlink"] * 2


def test_refs_pins_and_unsupported_inputs(tmp_path, monkeypatch):
    root = make(tmp_path / "repo")
    for path in ("../x", "dir/../x", ".git/index", "C:/x", "*", "/abs", "a\\b"):
        assert reader.survey([("A", root)], [path])["reasons"] == ["invalid_path"]
    pin = reader.pin(root)
    pins = iter([pin, (pin[0], "changed")])
    monkeypatch.setattr(reader, "pin", lambda _: next(pins))
    assert reader.survey([("A", root)], ["sample"])["reasons"] == ["head_or_index_changed"]
    with pytest.raises(reader.Hold, match="partial_git_output"):
        reader.entries(b"incomplete")
    monkeypatch.setattr(reader, "pin", lambda _: (_ for _ in ()).throw(PermissionError("secret")))
    report = reader.survey([("A", root)], ["sample"])
    assert report["reasons"] == ["unresolved_input"]
    assert "secret" not in json.dumps(report)


def test_reparse_parent_never_followed(tmp_path, monkeypatch):
    from types import SimpleNamespace
    root = make(tmp_path / "repo")
    original = Path.lstat

    def lstat(path):
        if path == root / "alias":
            return SimpleNamespace(st_mode=0o040755, st_file_attributes=0x400)
        return original(path)

    monkeypatch.setattr(Path, "lstat", lstat)
    assert reader.survey([("A", root)], ["alias/sample"])["reasons"] == ["linked_path"]


@pytest.mark.skipif(sys.platform == "win32", reason="directory symlinks require a host privilege")
def test_linked_parent_never_followed(tmp_path):
    root = make(tmp_path / "repo")
    (root / "alias").symlink_to(root, target_is_directory=True)
    assert reader.survey([("A", root)], ["alias/sample"])["reasons"] == ["linked_path"]

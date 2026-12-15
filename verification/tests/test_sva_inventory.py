"""Adversarial checks for physical, staged, public and live identities."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_aggregate_consumers as ac
import repo_inventory as inv
import release_check as release
import staged_guard as guard


def git(root, *args):
    return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                                    "user.email=test@example.invalid", *args], cwd=root)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_bytes(b"internal/\n.pytest_cache/\n*.ignored\n")
    (tmp_path / ".gitattributes").write_bytes(b"* -text\n")
    (tmp_path / "one file.json").write_bytes(b"{}")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "source")
    return tmp_path


def test_physical_partition_and_one_read(tmp_path, monkeypatch):
    for n in range(12):
        d = tmp_path / "internal" / str(n)
        d.mkdir(parents=True)
        (d / "hidden.py").write_bytes(b"\xff")
    hidden = tmp_path / ".sources"
    hidden.mkdir()
    expected = {t: set() for t in ac.TARGETS}
    for i, suffix in enumerate((".PY", ".Cjs", ".mJS", ".ts", ".js")):
        name = "test_checkout_bytes" + suffix
        key = ac.TARGETS[i % 3]
        (hidden / name).write_text(key, encoding="utf-8")
        expected[key].add(".sources/" + name)
    visited, reads = [], []
    real_scandir, real_read = os.scandir, Path.read_text

    def counted(path):
        visited.append(Path(path))
        return real_scandir(path)

    def read(path, **kwargs):
        reads.append(path)
        return real_read(path, **kwargs)

    monkeypatch.setattr(os, "scandir", counted)
    monkeypatch.setattr(Path, "read_text", read)
    hits, seen = ac.scan(tmp_path)
    assert visited == [tmp_path, hidden]
    assert len(set(reads)) == len(reads) == len(seen) == 5
    assert hits == expected and not (seen & ac.EXEMPT)


def test_physical_errors(tmp_path, monkeypatch):
    p = tmp_path / "source.js"
    p.write_bytes(b"\xff")
    with pytest.raises(RuntimeError, match="UTF-8"):
        ac.scan(tmp_path)
    with pytest.raises(OSError):
        ac.scan(tmp_path / "absent")
    monkeypatch.setattr(Path, "read_text", lambda *a, **k: ac._raise(PermissionError()))
    with pytest.raises(PermissionError):
        ac.scan(tmp_path)


def test_target_isolation_and_missing_history(repo, monkeypatch, capsys):
    monkeypatch.setattr(ac, "REPO", repo)
    with pytest.raises(RuntimeError):
        ac.baseline(ac.TARGETS[0])
    name = "other/test_checkout_bytes.py"
    (repo / "other").mkdir()
    (repo / name).write_text(ac.TARGETS[0], encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "baseline")
    monkeypatch.setattr(ac, "CUTOVER_COMMIT", git(repo, "rev-parse", "HEAD").decode().strip())
    monkeypatch.setattr(ac, "current_all", lambda: {t: {name} for t in ac.TARGETS})
    assert ac.main() == 1
    log = capsys.readouterr().out
    assert log.count("FAIL") == 2 and "PASS" in log
    assert ac.baseline(ac.TARGETS[0]) == {name}


def test_git_stream_and_alias_errors(tmp_path):
    for raw in (b"file", b"f\0\0", b"\xff\0"):
        with pytest.raises((RuntimeError, UnicodeError)):
            inv.records(raw)
    for name in ("../outside", "C:/outside", "/outside", "file:stream", "a/./b"):
        with pytest.raises(RuntimeError):
            list(inv._paths(tmp_path, [name]))
    (tmp_path / "x").write_bytes(b"x")
    with pytest.raises(RuntimeError):
        list(inv._paths(tmp_path, ["x", "X"]))
    with pytest.raises(FileNotFoundError):
        inv.real_files(tmp_path, require_git=True)


def test_ignored_tracked_and_unknown_git_failure(repo, monkeypatch):
    secret = repo / "internal" / "hidden.py"
    secret.parent.mkdir()
    secret.write_bytes(b"")
    git(repo, "add", "-f", "internal")
    with pytest.raises(RuntimeError, match="ignored"):
        inv.real_files(repo)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess([], 128, b"", b""))
    with pytest.raises(RuntimeError, match="incomplete"):
        inv.real_files(repo)


def test_staged_invalid_even_if_disk_fixed(repo):
    p = repo / "one file.json"
    p.write_bytes(b"{")
    git(repo, "add", ".")
    p.write_bytes(b"{}")
    with pytest.raises(RuntimeError, match="invalid staged JSON"):
        guard.preflight(repo)
    p.write_bytes(b"[]")
    git(repo, "add", ".")
    p.write_bytes(b"{}")
    with pytest.raises(RuntimeError, match="mismatch"):
        guard.preflight(repo)


def test_same_stat_and_new_queue_item(repo):
    p = repo / "one file.json"
    q = repo / "internal" / "commit-queue"
    q.mkdir(parents=True)
    (q / "request.json").write_bytes(b'{"message":"ok","paths":["-A"]}')
    pin = guard.checkpoint(repo)
    (q / "new.json").write_bytes(b'{"message":"second"}')
    assert guard.checkpoint(repo) != pin
    (q / "scoped.json").write_bytes(b'{"message":"x","paths":["one file.json"]}')
    with pytest.raises(ValueError, match="mixed"):
        guard.checkpoint(repo)
    stamp = p.stat().st_mtime_ns
    git(repo, "update-index", "--assume-unchanged", "one file.json")
    p.write_bytes(b"[]")
    os.utime(p, ns=(stamp, stamp))
    with pytest.raises(RuntimeError, match="mismatch"):
        inv.snapshot(repo)


def test_single_pass_rejects_untracked_new_public_content(repo, monkeypatch):
    monkeypatch.setattr(release, "REPO", repo)
    f = repo / ".extra"
    f.mkdir()
    (f / "bad.json").write_bytes(b"!")
    (f / "bad.py").write_bytes(b"(\0")
    (f / "bad.md").write_text("internal/" + "p.txt" + "\uac00", encoding="utf-8")
    errors = []
    release.publication_checks(list(release.files()), errors, [])
    for symptom in ("P0 fence", "english-only", "python parse", "NUL", "JSON parse"):
        assert any(symptom in e for e in errors)


def test_timestamp_alone_cannot_cover_a_changed_note(repo):
    notes = repo / "claims" / "A" / "notes"
    notes.mkdir(parents=True)
    src, pdf = notes / "math.tex.txt", notes / "math.pdf"
    src.write_bytes(b"source")
    pdf.write_bytes(b"synthetic PDF")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "pair")
    src.write_bytes(b"change")
    stamp = src.stat().st_mtime_ns + 10**9
    os.utime(pdf, ns=(stamp, stamp))
    git(repo, "add", ".")
    with pytest.raises(RuntimeError, match="unchanged PDF"):
        guard.check_pdf_delta(repo)


def test_scoped_request_rejects_extras_before_stage(repo):
    q = repo / "internal" / "commit-queue"
    q.mkdir(parents=True)
    (q / "request.json").write_bytes(b'{"message":"x","paths":["a"]}')
    (repo / "a").write_bytes(b"ok")
    guard.queue_pin(repo, enforce="prospective")
    (repo / "extra").write_bytes(b"not requested")
    with pytest.raises(ValueError, match="staged paths"):
        guard.queue_pin(repo, enforce="prospective")
    assert not guard.changed(repo)


def test_interrupted_attempt_and_post_commit_receipt(repo, monkeypatch):
    q = repo / "internal" / "commit-queue"
    q.mkdir(parents=True)
    (q / "request.json").write_bytes(b'{"message":"example","paths":["b"]}')
    (repo / "b").write_bytes(b"candidate")
    git(repo, "add", "b")
    verified = guard.checkpoint(repo)
    monkeypatch.setattr(guard, "__file__", str(repo / "verification/scripts/staged_guard.py"))

    def run(phase, expected=verified):
        monkeypatch.setattr(sys, "argv", ["guard", phase, "--expected", expected])
        return guard.main()

    assert run("begin") == 0
    assert run("begin") == 1
    assert run("committed") == 1
    git(repo, "commit", "-qm", "example")
    assert run("committed") == 0
    assert run("committed", "0" + verified[1:] if verified[0] != "0" else "1" + verified[1:]) == 1
    (q / "second.json").write_bytes(b'{"message":"second"}')
    assert run("committed") == 1
    assert (q / ".in-flight").read_text() == verified

def test_snapshot_metrics_and_serial_oracle(repo):
    import hashlib

    (repo / "mixed-\u03bb.bin").write_bytes(b"\x00\xff\n")
    git(repo, "add", ".")
    expected = hashlib.sha256()

    def field(data):
        expected.update(len(data).to_bytes(8, "big") + data)

    field(b"tect-public-v1")
    field(str(repo.resolve()).encode())
    field(git(repo, "ls-files", "--stage", "-z"))
    files = sorted(p for p in repo.iterdir() if p.is_file())
    for path in files:
        field(path.name.encode())
        expected.update(path.lstat().st_mode.to_bytes(8, "big"))
        expected.update(hashlib.sha256(path.read_bytes()).digest())
    metrics = {}
    assert inv.snapshot(repo, metrics=metrics) == expected.hexdigest()
    assert metrics == {"files": len(files), "bytes": sum(p.stat().st_size for p in files)}
    assert inv.snapshot_pair(repo, repo) == (expected.hexdigest(),) * 2


def test_pair_read_failure(repo, monkeypatch):
    old = inv.snapshot

    def broken(root, **kwargs):
        if root == "unreadable":
            raise PermissionError("read denied")
        return old(root, **kwargs)

    monkeypatch.setattr(inv, "snapshot", broken)
    for roots in ((repo, "unreadable"), ("unreadable", repo)):
        with pytest.raises(PermissionError):
            inv.snapshot_pair(*roots)

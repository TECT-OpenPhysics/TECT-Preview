"""Internal strict pair. No disk cache, accepted receipts or user-supplied state."""
from __future__ import annotations

import ast
from contextlib import redirect_stderr, redirect_stdout
from functools import partial
import hashlib
import io
import json
import locale
import os
from pathlib import Path
import subprocess
import sys
import time

import check_code_discipline as discipline
import gates


def _context():
    """Same interpreter and loaded rules; never emit environment values."""
    files = (__file__, gates.__file__, discipline.__file__, ast.__file__, sys.executable)
    digests = tuple((name, hashlib.sha256(Path(name).read_bytes()).digest()) for name in files)
    state = (gates.STRICT_AST_GATE, discipline.DERIVED_NAMES, discipline.JSON_MARKERS,
             str(discipline.REPO), str(Path.cwd()), sys.version, sys.flags, sys.path,
             sys.getfilesystemencoding(), locale.setlocale(locale.LC_ALL), sorted(os.environ.items()))
    return hashlib.sha256(repr((state, digests)).encode("utf-8", "surrogatepass")).digest()


class StrictAst:
    """One doctor -> release pair. Memoize successful per-file facts, not verdicts."""

    def __init__(self):
        self._context = None
        self._facts = {}
        self._inputs = None
        self.hits = 0
        self.stale = False

    def run(self, role, label, cmd):
        gate, args = gates.STRICT_AST_GATE
        expected = args if role == "doctor" else ("verification/scripts/" + args[0], *args[1:])
        if role not in {"doctor", "release"} or label != gate or tuple(cmd) != expected:
            return None  # Unregistered or changed invocation: retain the original subprocess.
        context = _context()
        current = set()
        pending = {}
        sharing = role == "release" and context == self._context

        def analyze(path, raw):
            # A fresh read and independent enumeration at both consumers.
            key = (path.as_posix(), path.stat().st_mode, hashlib.sha256(raw).digest())
            current.add(key)
            if sharing and key in self._facts:
                self.hits += 1
                return self._facts[key]
            facts = discipline.analyze(path, raw)
            pending[key] = facts
            return facts

        output = io.StringIO()
        with redirect_stdout(output):
            code = discipline.main(list(args[1:]), analysis=analyze)
        if _context() != context:
            self.stale = True
        if role == "doctor":
            self._inputs = current
            self._context = context
            self._facts = pending if code == 0 and not self.stale else {}
        elif self._inputs is not None:
            if self._inputs != current or not sharing:
                self.stale = True
            self._facts.clear()
        return subprocess.CompletedProcess(cmd, code, output.getvalue(), "")


def run_pair(timeout, *, durations=None):
    import doctor
    import release_check

    memo = StrictAst()
    outcomes = {}
    for name, module in (("doctor", doctor), ("release", release_check)):
        output = io.StringIO()
        start = time.monotonic()
        began = time.perf_counter_ns()
        with redirect_stdout(output), redirect_stderr(output):
            code = module.main(strict_ast=partial(memo.run, name))
        if time.monotonic() - start > timeout:
            code = 124
            output.write(name + " exceeded its strict time budget\n")
        if durations is not None:
            durations[name] = time.perf_counter_ns() - began
        outcomes[name] = [code, "\n".join(output.getvalue().splitlines()[-8:]) if code else ""]
    return {**outcomes, "hits": memo.hits, "stale": memo.stale}


if __name__ == "__main__":
    # The caller supplies no input, flags or prior result. Ordinary doctor and
    # release CLI calls cannot request a hit, including via their environment.
    if len(sys.argv) != 1:
        raise SystemExit(2)
    from check_research_continuity import COMMAND_TIMEOUT_SECONDS

    durations = {}
    outcome = run_pair(COMMAND_TIMEOUT_SECONDS, durations=durations)
    outcome["worker_ns"] = durations
    print(json.dumps(outcome, ensure_ascii=True))
    raise SystemExit(int(bool(outcome["doctor"][0] or outcome["release"][0] or outcome["stale"])))

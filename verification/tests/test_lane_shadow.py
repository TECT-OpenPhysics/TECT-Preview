"""Advisory only: fixed history, negative path classes, no implied review."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_lane_contract import case, lc, scope
from lane_shadow import _reason, shadow

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"


@pytest.mark.parametrize("repeat", [False, True])
def test_calculation_shape_never_grants_review(case, repeat):
    writer = case.lane("a")
    path = "codes/exch/fixed_transfer.py"
    grant = case.ctl.authorize("a", scope(case, [path], kind="tooling"))["contract"]
    (writer / path).parent.mkdir(parents=True)
    case.checkpoint(writer, path)
    if repeat:
        lc.git(writer, "revert", "--no-edit", "HEAD")
        (writer / path).parent.mkdir(parents=True, exist_ok=True)
        case.checkpoint(writer, path)
    req = case.ctl.submit("a", "HEAD", grant)
    report = shadow(case.ctl, req["id"])
    expected = "not_single_regular_addition" if repeat else "new_calculation_shape"
    assert report["reasons"] == {expected: 1}
    assert report["commits"] == (3 if repeat else 1)
    assert not report["can_skip_checks"] and report["authority"] == "none"
    assert case.ctl.needs_review(req)
    with pytest.raises(ValueError, match="tooling review"):
        case.ctl.checked(req["id"])
    lc.save(case.ctl.home / "requests" / (req["id"] + ".json"), dict(req, paths=[]))
    with pytest.raises(ValueError, match="Changed"):
        shadow(case.ctl, req["id"])


@pytest.mark.parametrize("path", ["verification/scripts/calculation.py", "codes/exch/__init__.py",
                                  "codes/exch/transfer.pth", "codes/exch/sitecustomize.py",
                                  "codes/exch/lane_control.py", "codes/exch/old_name.py",
                                  "verification/lean/registry.json", "claims/C6/status.json",
                                  "verification/catalog/kinds/verification.json", "pyproject.toml"])
def test_unresolved_or_protected(path):
    fresh = set() if path.endswith("old_name.py") else {path}
    assert _reason(path, fresh, {"sitecustomize", "lane_control"}) != "new_calculation_shape"

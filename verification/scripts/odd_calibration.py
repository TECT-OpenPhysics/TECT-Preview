"""T-055-STATE-013: synthetic controls for regional parity calibration."""
import argparse
import hashlib
import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

__version__ = "1.0.0"
__first_issued__ = "2026-12-21"
__version_issued__ = "2026-12-21"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-013-contract-v1.json"
PIN = "3afd178732a64c65b5efa609cbba77830b9f8b01a09667559259631997f45985"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-21-odd-calibration.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def feasible(q, a, b):
    """Exact projection of an independent interval box, positive orientation."""
    if not all(0 <= l <= h <= 1 for l, h in [q, a, b]):
        raise ValueError("Invalid interval")
    if a[1]+b[1] >= 1:
        raise ValueError("No guaranteed positive contrast")
    lo = max(F(0), (q[0]-a[1]) / (1-a[1]-b[0]))
    hi = min(F(1), (q[1]-a[0]) / (1-a[0]-b[1]))
    return None if lo > hi else (lo, hi)


def views(p, a, b):
    """Two idealized independent reads conditional on the same latent bit."""
    joint = {}
    for t, i, j in product(range(2), repeat=3):
        bit = [a, 1-b][t]
        joint[t, i, j] = [1-p, p][t] * [1-bit, bit][i] * [1-bit, bit][j]
    assert sum(joint.values()) == 1 and min(joint.values()) >= 0
    table = [sum(joint[t, i, j] for t in range(2)) for i, j in product(range(2), repeat=2)]
    q = sum(table[2:])
    error = sum(v for (t, i, j), v in joint.items() if t != i)
    assert q == a+(1-a-b)*p and abs(q-p) <= error
    return q, error, table


def verify():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    assert digest(ROOT / CONTRACT) == PIN
    for file, expected in read(ROOT / CONTRACT)["source_sha256"].items():
        assert digest(ROOT / file) == expected, file
    checks = {}

    def check(name, condition):
        assert condition, name
        checks[name] = True

    # INPUTS: artificial alternatives, NOT estimates from an experiment.
    channels = [(F(6, 25), F(3, 76), F(1, 12)), (F(38, 185), F(5, 84), F(1, 76))]
    cases = [views(*channel) for channel in channels]
    q, err, table = cases[0]
    check("same_full_pair_law_and_error", cases[0] == cases[1])
    check("positive_contrast", all(0 < a+b < 1 for p, a, b in channels))
    gap = abs(channels[0][0]-channels[1][0])
    check("latent_probabilities_separated", gap > 0)
    # Independent test oracles for the synthetic case.
    check("oracle_registered", q == F(1, 4))
    check("oracle_error", err == F(1, 20))
    check("oracle_table", table == [F(x, 912) for x in (641, 43, 43, 185)])
    def point(x):
        return (x, x)

    for i, (p, a, b) in enumerate(channels):
        check(f"known_channel_{i}", feasible(point(q), point(a), point(b)) == point(p))
    box = [tuple(sorted(pair)) for pair in list(zip(*channels))[1:]]
    outer = feasible(point(q), *box)
    check("joint_coverage", all(outer[0] <= p <= outer[1] for p, _, _ in channels))
    check("incompatible", feasible(point(F(0)), *box) is None)
    check("uninformative_signal", feasible((F(0), F(1)), *box) == (0, 1))
    for i, (lo, hi) in enumerate(((0, 1), (1, 1), (-1, 0), (1, 0))):
        try:
            feasible(point(q), (F(lo), F(hi)), point(F(0)))
        except ValueError:
            check(f"reject_{i}", True)
        else:
            raise AssertionError("Bad channel accepted")
    # Hostile interval test: test equivalence against direct forward overlap.
    grid = [F(k, 4) for k in range(5)]
    intervals = [(l, u) for l in grid for u in grid if l <= u]
    tested = 0
    for qi, ai, bi in product(intervals, repeat=3):
        if ai[1]+bi[1] >= 1:
            continue
        interval = feasible(qi, ai, bi)
        for p in grid:
            qs = [(1-p)*a+p*(1-b) for a, b in product(ai, bi)]
            assert (max(qs) >= qi[0] and min(qs) <= qi[1]) == (
                interval is not None and interval[0] <= p <= interval[1])
            tested += 1
    check("grid_forward_overlap", tested > 0)
    laws = [((0, 0), (1, 1)), ((0, 1), (1, 0))]
    marginals = [[F(sum(column), len(law)) for column in zip(*law)] for law in laws]
    odd = [F(sum(sum(pair) % 2 for pair in law), len(law)) for law in laws]
    check("same_site_marginals", marginals[0] == marginals[1])
    check("different_regional_parity", set(odd) == {0, 1})
    return dict(task="T-132", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, forward_grid_points=tested, q=str(q), error=str(err),
                channels_p_a_b=[list(map(str, c)) for c in channels],
                joint_00_01_10_11=list(map(str, table)), gap=str(gap),
                worst_case_floor=str(gap/2), box_projection=list(map(str, outer)),
                regional_odd=list(map(str, odd)),
                scope="Synthetic controls only, not an EXCH instrument, trial, estimate or prediction.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    report = verify()
    if args.write_run:
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(report, indent=2)+"\n")
    elif read(RUN) != report:
        raise ValueError("Run drift")
    print(f"ODD-CALIBRATION: PASS ({len(report['checks'])} checks; synthetic only)")


if __name__ == "__main__":
    main()

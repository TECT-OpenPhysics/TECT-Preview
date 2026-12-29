"""R-623: exact Fourier, symmetry and estimate checks, not a flow solver."""
import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import permutations, product
import json
from pathlib import Path

import rough_gap
import sixth_transport
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-29"
__version_issued__ = "2026-12-29"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-025-contract-v1.json"
PIN = "1ad6cf3fc55aee0722bb07cb161862850951567a1a314a420d65fa5d3e4b1385"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-29-robust-sixth.json"
read, digest = rough_gap.read, rough_gap.digest


def add(i, j):
    return tuple(a+b for a, b in zip(i, j, strict=True))


def neg(i):
    return tuple(-a for a in i)


def signed(keys):
    return set(keys) | {neg(p) for p in keys}


def radius(p):
    return max(map(abs, p))


def moments(check, n, a):
    # Independent signed convolution, no numerical phases or root fitting.
    u, v = (0, n, 0), (0, 0, n)
    diag, other = add(u, v), add(u, neg(v))
    A = tuple(3*j for j in diag)
    for sign in (-1, 1):
        prefix = f"B_{sign}_"
        modes = {u: 1, v: 1, diag: sign, other: sign*a}
        b = {p: Q(c, 2) for j, c in modes.items() for p in (j, neg(j))}
        check(prefix+"variance", sum(c*c for c in b.values()) == (3+a*a)/2)
        d = set(b) | signed([A])
        check(prefix+"orthogonal", A not in b and neg(A) not in b)
        cubic = sum(b[i]*b[j]*b[k] for i, j, k in product(b, repeat=3)
                    if add(add(i, j), k) in (A, neg(A)))
        check(prefix+"repair_derivative", 4*sign*cubic/2 == Q(1, 2))
    return d


def tail(check, m, n, M, base):
    tag = f"m{m}_"
    p = (m, n*(m+1)+1, n*(m+3))
    q = (5*m, n*(m+1), n*(m+3)+1)
    new = signed([p, q])
    k = (max(map(radius, new))+1)//2
    check(tag+"minimal_mask", max(map(radius, new)) <= 2*k
          and max(map(radius, new)) > 2*(k-1))
    check(tag+"separation", m > M and m % 2 == 1 and len(new) == 4
          and min(map(radius, base | new)) > M and not (new & base))
    # W contains two axial U factors; sigma includes all combinations.
    U = [(j, 0, 0) for j in (-2, 0, 2)]
    all_b = base | new
    check(tag+"W", all(radius(add(add(i, j), l)) > M
                        for i, j, l in product(U, U, all_b)))
    check(tag+"sigma", all(radius(add(i, j)) > M or i == neg(j)
                           for i, j in product(all_b, repeat=2)))
    # Each Z mode contributes 1/(2 sqrt(2)); all axial zero sums must
    # also balance the two independent phase tags. Odd counts vanish.
    for order in range(1, 5):
        tuples = [xs for xs in product(new, repeat=order) if sum(x[0] for x in xs) == 0]
        check(tag+f"phase_balance_{order}", all(
            xs.count(p) == xs.count(neg(p)) and xs.count(q) == xs.count(neg(q))
            for xs in tuples))
        check(tag+f"conditional_{order}", Q(len(tuples), 8**(order//2))
              == {1: 0, 2: Q(1, 2), 3: 0, 4: Q(9, 16)}[order])
    return p, q, k

def symmetries(check, m, n, p, q, angles):
    tag = f"m{m}_"
    # Check all 48 signed permutations. Both isolated shells are unique.
    hits = []
    for perm in permutations(range(3)):
        for signs in product((-1, 1), repeat=3):
            if tuple(p[i]*s for i, s in zip(perm, signs, strict=True)) in (p, neg(p)):
                hits.append((perm, signs))
    check(tag+"shells", 3*n < radius(p) < radius(q) and
          hits == [((0, 1, 2), (s, s, s)) for s in (-1, 1)])
    # Complete phase relations, in units of pi, with optional global sign.
    def allowed(a, b, orientation, flip, extra=True, opposite=False):
        result = []
        for j, y, z in product(range(2), range(2*n), range(2*n)):
            if (y-flip) % 2 or (z-flip) % 2:
                continue
            if any((d+int(opposite)-flip) % 2 for d in (y+z, y-z)):
                continue
            def shift(t):
                return j*t[0]+Q(y*t[1]+z*t[2], n)
            if (shift(p)+a-orientation*b-flip) % 2:
                continue
            if extra and (shift(q)-flip) % 2:
                continue
            result.append((j, y, z))
        return result

    for i, a in enumerate(angles):
        check(tag+f"all_self_{i}", allowed(a, a, 1, 0) == [(0, 0, 0)]
              and not allowed(a, a, -1, 0) and not allowed(a, a, -1, 1)
              and not allowed(a, a, 1, 1))
        check(tag+f"one_mode_leaves_translations_{i}", len(allowed(a, a, 1, 0, False)) > 1)
    for opposite in (False, True):
        check(tag+f"distinct_{opposite}", not any(allowed(*angles, o, f, opposite=opposite)
                                                  for o, f in product((-1, 1), (0, 1))))
    check(tag+"diagonal_guard", (0, n, n) in allowed(0, 0, 1, 1, opposite=True)
          and (0, n, n) not in allowed(0, 0, 1, 1))
    check(tag+"bad_zero_phase", bool(allowed(0, 0, -1, 0)))


def faces(check, k, J):
    # Test both real cosine shifts at the actual edge, with no wraparound.
    out = [(i, s) for i in range(-2*k, 2*k+1) for s in (-J, J)
           if abs(i+s) > 2*k]
    check(f"outer_faces_{k}", len(out) == 2*J
          and set(i for i, s in out) == {sign*(2*k-j)
              for j in range(J) for sign in (-1, 1)})
    test = Counter(i+s for i, s in out)
    check(f"edge_{k}", test[2*k+J] == test[-2*k-J] == 1
          and test[2*k] == test[-2*k] == 0)

def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    checks = {}

    def check(key, truth):
        if not truth or key in checks:
            raise ValueError(key)
        checks[key] = True

    inherited = {}
    for src in (rough_gap, sixth_transport):
        ref = read(src.RUN)
        ref.pop("partial_lean")
        check("replay_"+ref["id"], src.verify() == ref)
        inherited[ref["id"]] = len(ref["checks"])
    ref = read(sixth_transport.RUN)
    pair = read(sixth_transport.CONTRACT)
    x, w = spec["inputs"], spec["witness"]
    M, n = x["M"], x["N"]
    check("pinned_observable", x == pair["inputs"] and spec["observable"] == pair["observable"]
          and M == x["mode"][0] and n > M and x["charge_weights"] == ["1/2", "1"])
    check("baseline", Q(ref["fifth_open"][0]) > 0)
    weights = list(map(Q, x["charge_weights"]))
    check("charge_wrong_weight", 2*weights[0] == weights[1] and 2*weights[1] != weights[1])
    base = moments(check, n, Q(x["a"]))
    angles = list(map(Q, w["phase_over_pi"]))
    probes = []
    for m in w["tests"]:
        p, q, k = tail(check, m, n, M, base)
        symmetries(check, m, n, p, q, angles)
        faces(check, k, M)
        probes.append(dict(m=m, first=list(p), second=list(q), K=k))
    # Hostile: 1:3 permits a fourth-order resonance absent at 1:5.
    check("unsafe_ratio", sum((1, 1, 1, -3)) == 0 and sum((1, 1, 1, -5)) != 0)
    # R-622 gap normalized to one; no inference of a numerical radius.
    gap = 1-2*Q(1, 8)
    check("two_states", gap == Q(3, 4))
    check("four_defects", gap-4*Q(1, 16) == Q(1, 2))
    check("too_large_bound_not_a_flow", 1-2*Q(3, 4) < 0)
    return dict(id="R-623", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited=inherited, probes=probes,
                scope="Finite algebra and symmetry fixtures; no PDE, radius or clock simulation.")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/RobustSixth.lean"
        full = harness.run(args.lean_cache.resolve(), Path.home()/".elan")
        result["partial_lean"] = {k: full[k] for k in ("compiler_version", "toolchain",
                                  "source_sha256", "package_revisions", "declarations", "exit_code")}
    if args.write_run:
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(result, indent=2)+"\n")
    else:
        known = read(RUN)
        if not args.lean_cache:
            known.pop("partial_lean")
        if result != known:
            raise ValueError("Run drift")
    print("ROBUST-SIXTH: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

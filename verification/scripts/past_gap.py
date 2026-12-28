"""One noisy population read: exact masks, jets, and conditional margins."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

import sympy as S
import rough_gap as prior
import past_charge as old_game
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-28"
__version_issued__ = "2026-12-28"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-021-contract-v1.json"
PIN = "5ee200de79cd1c94fa63bbd84b22d42aa6f177d810749d2d62eee5d069549248"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-28-past-gap.json"
read, digest = prior.read, prior.digest
R = S.Rational


def predict(past, present, imag, t, h, e, p, r, ell):
    """Only noisy scalar, observed zero modes, times and public parameters."""
    z = past-present-2*e*h*imag
    levels = [e**2*h**2*(R(35, 18)*p**2-4*mask*p*r**2) for mask in (0, 1)]
    base = min(levels, key=lambda x: abs(x-z))
    return (1 if base >= z else -1)*3*ell*t/4


def moments(N, K):
    modes = [(i*d, j*d, d*u, d*v, v) for i, j, u, v in
             ((1, 0, 0, 0), (0, 1, 0, 0), (1, 1, 1, 0), (1, -1, 0, 1))
             for d in (-1, 1)]
    cnt = Counter()
    for row in product(modes, repeat=5):
        if max(abs(sum(x[k] for x in row[:3])) for k in (0, 1))*N > 2*K:
            continue
        i, j, a, b, m = map(sum, zip(*row))
        if not i and not j:
            cnt[a, b, m] += 1
    return cnt

def jets(check):
    # Pointwise real slice after testing against the outer B so its
    # projection can be moved. F=P_2K B^3. Drop only axial terms times B.
    B, F, U, A, e, t, h = S.symbols("B F U A e t h", real=True)
    for j in (0, 1):
        x = -2*e*j*B*U
        u1 = x-S.I*A
        b1 = F+S.I*e*U**2
        h1 = 2*U*u1
        re_u2 = -2*e*B*x
        im_b2 = -B**2*F+e*S.re(h1)
        linear = S.im(S.conjugate(b1)*U**2-S.I*B*h1)
        second = -im_b2*U**2/2+S.im(S.conjugate(b1)*h1)-B*(S.re(u1**2)+U*re_u2)
        # Symbolic averaging: odd single B has zero mean.
        centered = S.expand(second).subs(F, S.Symbol("f", real=True))
        centered -= B*centered.coeff(B, 1)
        want = B**2*F*U**2/2-2*A*U*F-8*e**2*j*B**3*U**2
        check(f"linear_{j}", S.expand(linear+e*U**4-4*e*j*B**2*U**2) == 0)
        check(f"cubic_{j}", S.expand(centered.subs(S.Symbol("f", real=True), F)-want) == 0)
        check(f"backward_{j}", S.expand(S.integrate(-2*e*(linear*t+want*t**2), (t, 0, -h))
              +e*linear*h**2-2*e*want*h**3/3) == 0)


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    old = prior.verify()
    saved = read(next(p for p in spec["source_sha256"] if p.endswith("-rough-gap.json")))
    saved.pop("partial_lean")
    assert old == saved and spec["inputs"]["family"] == prior.CONTRACT
    checks = {}

    def check(key, value):
        assert value and key not in checks, key
        checks[key] = True

    historic = old_game.verify()
    oracle = read(old_game.RUN)
    oracle.pop("partial_lean")
    check("R616_replay", historic == oracle)
    jets(check)
    Jmin, Jmax = R("0.000006"), R("0.000020")  # proposed certificate thresholds
    pins = spec["source_sha256"]
    e = R(read(next(x for x in pins if x.endswith("EXCH-001-contract-v1.json")))["model"]["inserted_parameters"]["epsilon"])
    ell = R(read(next(x for x in pins if x.endswith("fixed-wave.json")))["slope_floor"])
    cap = R(read(old_game.CONTRACT)["inputs"]["amplitude_max"])
    # R-616 section 6 enclosures (replayed above), not fitted to trajectories.
    lo, hi = R(".1175720768512"), R(".1175720768514")
    pl, ph = (R(43, 216)-2*u**2 for u in (hi, lo))
    d0, d1 = -R(".0596")-R(".016")*ph, -R(".0593")+R(".016")*ph
    beta2 = hi**2/6
    ceiling = R(".000230")
    check("ratio", ceiling/ell+R(5, 8) < R(5, 3))
    check("masked", R(".033")*ell-R(".004")*ceiling > Jmin
          and (R(".033")+R(".004"))*ceiling < Jmax)
    expected = [historic["fifth"], [180, 240, 120, 60]]  # second oracle: pair insertions
    for N, K in spec["inputs"]["masks"]:
        assert N > 0 and K >= 2 and 2*K >= N
        counts = moments(N, K)
        j = int(N <= K)
        check(f"mask_{N}_{K}", counts == Counter({(sg*(1-a%2), sg*(a%2), a): n
              for a, n in enumerate(expected[j]) for sg in (-1, 1)}))
    a, b, c, d = expected[1]
    # J=(D1/p-8e²+Lx)*s + (Ly-Lx)*sy. 0 < Ly-Lx < Ly.
    Lx, Ly = (beta2*(k+l*cap**2)/12 for k, l in ((a, c), (b, d)))
    small = R(".000228")*cap
    check("fifth_order", a+c*cap**2 < b and Lx < R(".035") and Ly < R(".047"))
    check("full", (8*e**2-d1-Lx)*ell-Ly*small > Jmin
          and (8*e**2-d0)*ceiling+Ly*small-ell*lo**2*a/(24*(3+cap**2)) < Jmax)
    check("separate_centers", 4*e**2*pl*lo**2 > 2*2*e*(Jmax+Jmin)/3)
    # Exact fixtures at both possible centers and both error extremes.
    h, r = R(1, 10000), lo
    p = R(43, 216)-2*r*r
    kappa = 2*e*h**3/3
    I0, S0 = R(1, 11), R(1, 17)
    for j, sign, noise in product((0, 1), (-1, 1), (-1, 1)):
        baseline = S0+2*e*h*I0+e**2*h**2*(R(35, 18)*p**2-4*j*p*r**2)
        y = baseline+kappa*Jmin*(-sign+noise*R(3, 4))
        check(f"rule_{j}_{sign}_{noise}", predict(y, S0, I0, h, h, e, p, r, ell)
              == sign*3*ell*h/4)
    return dict(id="R-620", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R619=len(old["checks"]), masks=spec["inputs"]["masks"],
                certified_coefficient_interval=list(map(str, (Jmin, Jmax))),
                noise_factor=str(2*e*Jmin/12), gain_factor=str(R(5, 48)*ell),
                scope="Coefficient and decision checks. Not numerical control of an arbitrary R-619 radius.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/PastGap.lean"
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
    print("PAST-GAP: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

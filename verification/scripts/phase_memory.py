"""R-613. Exact phase fiber, time and conditional covariance certificates.

The finite flow and conditioning arguments are analytic. No synthetic
sample or detector model substitutes for the continuous phase integral.
"""
import argparse
import json
from itertools import product
from collections import Counter
from pathlib import Path

import sympy as S

import cubic_memory as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-26"
__version_issued__ = "2026-12-26"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-014-contract-v1.json"
PIN = "facde68f657a0359bdef4066fa9a9b2feacdc5e8efbb7e6e6fe0a4ba151e77f9"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-26-phase-memory.json"
EXTRA = {
    "claims/C6-SPACETIME-SIGNATURE/notes/cubic-memory-261215-v1.0.tex.txt": "cd54dbab752b2ddb3cfe02ef98ee884bbc031e68f5ddd9d1c8d5f07cbf301ffe",
    "strategy/physical-candidates/T-055-STATE-007-result-v1.json": "de9255d68e7b72ee0d4b0638226e2f232057cfcf50f3e6b18824c0a7346a28f1",
    "verification/scripts/cubic_memory.py": "ab0c431431abb0bfb98901a7d2b99d69b0a815ea8ccca99bf61fe45976aa47d3"
}
digest, read = prior.digest, prior.read


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    contract = read(CONTRACT)
    pins = contract["source_sha256"]
    for path, pin in (pins | EXTRA).items():
        assert digest(ROOT / path) == pin, path
    prev = prior.verify()
    parent = prior.prior.verify()
    R = S.Rational
    left, right, err = (R(contract["inputs"][k]) for k in ("left", "right", "absolute_endpoint_error"))
    e = R(read(next(k for k in pins if k.endswith("EXCH-001-contract-v1.json")))
          ["model"]["inserted_parameters"]["epsilon"])
    checks = {}

    def check(name, ok):
        assert ok, name
        checks[name] = True

    check("original_budget", list(map(str, (left, right))) == parent["window"]
          and str(err) == parent["absolute_noise"] and 0 < left < right <= R(1, 500))
    # First gate. Track full transverse frequencies and phase harmonics.
    a, b, z = S.symbols("a b z", nonzero=True)
    cos = (z+1/z)/2
    modes = [(x*s, y*s, k*s) for x, y, k in [(1, 0, 0), (0, 1, 0), (1, 1, 1)]
             for s in (-1, 1)]

    def moment(n, at=(0, 0), atoms=modes):
        counts = Counter(tuple(map(sum, zip(*c))) for c in product(atoms, repeat=n))
        return sum(R(v, 2**n)*z**k for (i, j, k), v in counts.items() if (i, j) == at)

    wave = (a+1/a+b+1/b+a*b*z+1/(a*b*z))/2
    raw = [moment(n) for n in range(1, 5)]
    for n, expected in enumerate([0, R(3, 2), R(3, 2)*cos, R(45, 8)], 1):
        check(f"phase_{n}", S.expand(raw[n-1]-expected) == 0)
        check(f"laurent_{n}", S.expand(wave**n).coeff(a, 0).coeff(b, 0).expand() == S.expand(raw[n-1]))
    scale = 1/S.sqrt(raw[1])
    check("all_phase_charge_energy", raw[1]*scale**2 == 1 and raw[3]*scale**4 == R(5, 2))
    check("zero_projected_conversion", raw[0] == 0 and all(i or j for i, j, _ in modes))
    check("edge_leakage", S.expand(moment(2, (1, 0))*scale**2 - z/3) == 0)
    check("no_diagonal", moment(3, atoms=modes[:4]) == 0)
    r, p, x, y = S.symbols("r p x y", real=True)
    check("current", S.im(S.conjugate(S.I*x)*S.I*y) == 0)
    check("cubic_slope", S.expand(scale**3*raw[2]-scale*cos) == 0)
    check("uniform_circle", S.expand(cos**2).coeff(z, 0) == R(1, 2) and cos.coeff(z, 0) == 0)
    check("degenerate_law", cos.subs(z, S.I) == 0)
    # R-607 input bounds, R-608 axial weak test. No cosine truncation.
    rlo, rhi = R(".117"), R(".12")
    plo, phi = R(".17"), R(".18")
    amin, amax = R(".00022"), R(".000255")
    check("mass_bounds", plo < R(43, 216)-2*rhi**2 < R(43, 216)-2*rlo**2 < phi)
    check("slope", amin < plo*scale*rlo**3 < phi*scale*rhi**3 < amax)
    mmax = R(".0015")
    check("cubic_size", scale*rhi**3 < mmax)
    uA, bA = R(6), R(".31")
    check("axial_sum", R(1, 2)+S.sqrt(R(8, 3))/(2*R(".15")) < uA)
    check("three_index_bootstrap", 3*scale*rhi+(bA+bA**3+e*uA**2)*right < bA)
    vel, lip, test = R(".17"), R(".22"), R(".31")
    check("reservoir_difference", (1+bA**2)*rhi+e/2 < vel)
    check("cubic_difference", (1+3*bA**2)*vel < lip)
    check("axial_test", R(".7")*S.sqrt(phi)+18*right < test)
    check("weak_variation", 12+95+12+R(".93")*2+11 < 132)
    weak = R(1300)
    check("weak_order", 132*9+2*e*vel+R(81, 2) < weak)
    frozen = lip*test/2 + 9*mmax
    drive = e*(4*weak/3+R(18**2, 2))
    rem = R(".064")
    check("uniform_remainder", frozen+right*drive < rem)
    # Same lag, opposite time, joint errors arbitrary. Complete a square before averaging.
    check("signed_square", S.expand(2*(p+x)*(p+y)-p**2+x**2+y**2-(p+x+y)**2) == 0)
    radius = rem*right+err/left
    gap = ((amin/2)**2-radius**2)*left**2
    check("robust_negative", radius < amin/2 and gap > 0)
    ideal_slope = R(".000155")
    check("rms_lower", amin**2/2 > ideal_slope**2 and ideal_slope > rem*right)
    ideal_rate = ideal_slope**2-2*ideal_slope*rem*right
    ideal = ideal_rate*left**2
    check("ideal_gap", ideal > gap)
    # Hostile error aligned with cos(phi); at left lag it can amplify
    # covariance by more than its ideal size. A stronger absolute comparison
    # below is a sensitivity calculation, not a new primary error budget.
    u_ratio = R(".708")
    check("sqrt_control", u_ratio**2 > R(1, 2))
    amp_min = err**2+2*err*(amin*left*R(7, 11)-rem*left**2)
    amp_max = (u_ratio*amax*left+rem*left**2)**2
    check("amplification", amp_min > amp_max)
    half_rate = err/(2*left)
    half_cost = 2*half_rate*(u_ratio*amax+rem*right)+half_rate**2
    check("half_budget", 0 < half_cost < ideal_rate)
    return dict(id="R-613", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R607_checks=len(parent["checks"]),
                inherited_R608_checks=len(prev["checks"]), moments=list(map(str, raw)),
                window=[str(left), str(right)], error=str(err), frozen=str(frozen), drive=str(drive),
                remainder=str(rem), radius_over_lag=str(radius), ideal_floor=str(ideal),
                noisy_floor=str(gap), aligned_shift_lower=str(amp_min), left_size_upper=str(amp_max),
                half_error_residual_floor=str((ideal_rate-half_cost)*left**2),
                scope="Conditional population covariance on the exact phase fiber. No physical measurement.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/PhaseMemory.lean"
        result = harness.run(opt.lean_cache.resolve(), Path.home()/".elan")
        report["partial_lean"] = {k: result[k] for k in ("compiler_version", "toolchain",
                                   "source_sha256", "package_revisions", "declarations", "exit_code")}
    if opt.write_run:
        if not opt.lean_cache:
            parser.error("Lean required for issuance")
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(report, indent=2)+"\n")
    else:
        issued = read(RUN)
        if not opt.lean_cache:
            issued.pop("partial_lean")
        if report != issued:
            raise ValueError("Report drift")
    print(f"PHASE-MEMORY: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

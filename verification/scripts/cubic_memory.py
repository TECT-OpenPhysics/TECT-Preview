"""R-608. An unresolved phase square after matching the projected cubic.

Exact Laurent and independently indexed Fourier checks; analytic bounds on
the original finite flow are proved in the note, not by a time discretization.
"""
from itertools import product
import argparse
import json
from pathlib import Path

import sympy as S

import triad_memory as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-007-contract-v1.json"
PIN = "4db9cd031e759dac59165139aca71fc0684aa4088c8cbeb8379e1bef4f5e0e0c"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-15-cubic-memory.json"
digest, read = prior.digest, prior.read


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for file, expected in pins.items():
        assert digest(ROOT / file) == expected, file
    inherited = prior.verify()
    inputs = read(next(f for f in pins if f.endswith("EXCH-001-contract-v1.json")))["model"]
    R, I = S.Rational, S.I
    e = R(inputs["inserted_parameters"]["epsilon"])
    checks = {}

    def check(name, truth):
        assert truth, name
        checks[name] = True

    x = S.Symbol("x")
    f = (x+1/x)/2

    def mode(poly, k=0):
        return S.expand(poly).coeff(x, k)

    m2, m4, m8 = (mode(f**n) for n in (2, 4, 8))
    check("standing_cubic", mode(f) == mode(f**3) == 0 and mode(f**3, 1) == R(3, 8)
          and mode(f**3, 3) == R(1, 8))
    check("energy_and_signal", m2 == R(1, 2) and m4/m2**2 == R(3, 2)
          and m8/m4**2 == R(35, 18))
    a, b, d, g = S.symbols("a b d g", real=True)
    A, D = a+I*b, d+I*g
    poly = (A+D*f)**2*(S.conjugate(A)+S.conjugate(D)*f)
    aa, dd = a*a+b*b, d*d+g*g
    check("mean", S.expand(mode(poly)-(aa+dd)*A-D**2*S.conjugate(A)/2) == 0)
    check("fundamental", S.expand(2*mode(poly, 1)-(2*aa+3*dd/4)*D-A**2*S.conjugate(D)) == 0)
    check("no_fold", mode(poly, 3) != 0 and mode(poly, 2) != 0)
    # Independent convolution of signed modes, linearized before projection.
    r, h, u, v = S.symbols("r h u v", real=True)
    slopes = []
    for label, phase in (("real", 1), ("imaginary", I)):
        wave = {-1: phase*r/S.sqrt(2), 0: 0, 1: phase*r/S.sqrt(2)}

        def cubic(w, j):
            return sum(w[l]*S.conjugate(w[m])*w[n] for l, m, n in product(w, repeat=3)
                       if l-m+n == j)

        velocity = {j: -I*(wave[j]+cubic(wave, j)-(e*h if not j else 0)) for j in wave}
        check("common_" + label, velocity[0] == I*e*h and cubic(wave, 0) == 0)
        check("current_" + label, S.im(S.conjugate(phase*u)*phase*v) == 0)
        t = S.Symbol("t", real=True)
        jet = {j: wave[j]+t*velocity[j] for j in wave}
        dc = S.expand(cubic(jet, 0)).coeff(t, 1)
        acceleration = -I*(velocity[0]+dc-e*(u+I*v))
        slopes.append(S.expand(S.re(acceleration)))
    check("independent_gap", S.expand(slopes[1]-slopes[0]-2*e*r**2*h) == 0)
    check("no_anomalous_term_no_gap", S.expand(slopes[1]-e*r**2*h-(slopes[0]+e*r**2*h)) == 0)
    check("zero_carrier", e == R(1, 16) and S.expand((slopes[1]-slopes[0]).subs(r, 0)) == 0)

    # Input enclosures and deliberately rounded test oracles from the proof.
    lo, hi, pl, ph = R(".117"), R(".12"), R(".17"), R(".18")
    shift = (m4/m2**2-1)*hi**4/4+e*ph*hi
    check("level", pl < R(43, 216)-2*hi**2 < R(43, 216)-2*lo**2 < ph
          and shift < R(".0015") < R(".003"))
    check("initial_sup", ph/m4 < R(".7")**2 and S.sqrt(2)*hi < R(".17"))
    check("wiener", R(1, 2)*(1+S.sqrt(R(8, 3))/R(".15")) < 6)
    check("bootstrap", 1+1+1+m2+e*36 < 6 and 1+2+R(3, 4)+1 < 5
          and R(".17")+R(5, 500) < R(".2") and R(6, 500) < 1)
    am, dm = R(".012"), R(".2")
    speed = R("3.5")*am+e/2
    first = (R("3.5")*R(".08")+18*e)/2
    drift = 6*am+R(3, 2)*2*dm*5
    ar = (R("1.06")*R(".71")+R("3.1")*R(".08"))/3
    check("envelope", speed < R(".08") and first < R(".71") and 1+3*hi**2 < R("1.06")
          and drift < R("3.1") and ar < R(".34"))
    test_bounds = [(0, 1), (1, 1), (2, 2), (4, 12)]
    check("test_projection", all(R(".7")**3*R("2.4")**j < b for j, b in test_bounds))
    q2 = 2+2+4*4
    s2 = 2*(2*4+q2)
    b2 = 3*R(".005")*(2*6*s2+2*14**2)
    check("hessian", q2 == 20 and s2 == 56 and b2 < 16)
    db = R("2.52")
    div = 3*db+db+2*R(".54")
    point = R(16*9, 2) + 16+2*db+db/2
    check("class_II", div < 12 and point < 95)
    check("potential", 1+3*R(".43")+5*R("1.62") < 11)
    weak_h = 132*9+2*e*R(".08")+R(9**2, 2)
    check("weak_pairing", 12+95+14+11 == 132 and weak_h < 1300)
    scalar = e*(1300*R(4, 3)+R(18**2, 2))+e*R("1.06")*18/4+R(".34")/2
    check("scalar_remainder", scalar < 120)
    leading = e*lo**2*pl**2*m8/m4**2
    left, right = R(5, 10**8), R(1, 10**7)
    gap = (leading-2*120*right)*left**2
    check("gap", leading > R(".000048") and gap > R(6, 10**20))
    check("window", 0 < left < right <= R(1, 500) and leading-240*R(1, 500) < 0)
    return dict(id="R-608", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R607_checks=len(inherited["checks"]),
                leading_lower=str(leading), window=list(map(str, (left, right))),
                scalar_cost=str(scalar), gap_lower=str(gap), minimax_lower=str(gap/2),
                scope="Exact identities and bounds only. Analytic flow proof in the note.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/CubicMemory.lean"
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
    print(f"CUBIC-MEMORY: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

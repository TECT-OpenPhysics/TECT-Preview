"""R-603: exact endpoint brackets and checks for the nodal recovery obstruction.

No grid, limiting evolution, or approximate energy matching. The smooth
approximation, sign crossing and Fourier tail proofs are in the paper.
"""
import argparse
from collections import defaultdict
from fractions import Fraction as F
from math import comb
import json
from pathlib import Path

import sympy as S

import geo002_growth as growth
import pah_v2_gd001_lean as harness

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-002-contract-v1.json"
PIN = "40accf0fc3c9c1d633fc68fc87842fd7ba2e708d0786b7be12a7a222fe26cfc8"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-14-spatial-stability.json"
digest = growth.digest


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def fourier():
    """Independent Laurent multiplication, including both signs of each mode."""
    def mul(left, right):
        out = defaultdict(F)
        for i, a in left.items():
            for j, b in right.items():
                out[i+j] += a*b
        return out

    z = {-1: F(1, 2), 1: F(1, 2)}
    f = mul(z, z)
    mass = mul(f, f)[0]
    rho = {n: a/mass for n, a in mul(f, f).items()}
    return (mass, mul(rho, rho)[0], mul(mul(rho, rho), rho)[0],
            sum(n*n*a*a for n, a in rho.items()),
            *(sum(n**i*a*a for n, a in f.items())/mass for i in (2, 4)))


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for path, pin in pins.items():
        assert digest(ROOT / path) == pin, path
    base = growth.replay()
    assert base["checks"]["root"] and base["checks"]["convex"]
    params = read(next(k for k in pins if k.endswith("production_functional_manifest.json")))["parameters"]
    checks = {}

    def val(key):
        return F(str(params[key]))

    def check(label, ok):
        if not ok:
            raise AssertionError(label)
        checks[label] = True

    def mean(n):
        return F(comb(n, n//2), 2**n) if n % 2 == 0 else F(0)

    mass = mean(4)
    m4, m6 = mean(8)/mass**2, mean(12)/mass**3
    grad = 16*(mean(6)-mean(8))/mass**2
    slope = 4*(mean(2)-mean(4))/mass
    bend = 4*(1-4*mean(2)+4*mean(4))/mass
    exact = mass, m4, m6, grad, slope, bend
    check("independent_laurent", fourier() == exact)
    # Published identities are comparison oracles, not calculation inputs.
    check("moment_oracles", exact == (F(3, 8), F(35, 18), F(77, 18), F(40, 9), F(4, 3), F(16, 3)))
    lo, hi = F(".17"), F(".18")  # proof interval, checked against R-593 below
    pl, ph = map(F, base["p"])
    check("mass_range", lo < pl <= ph < hi)
    s = -3*val("lambda")/(4*val("gamma"))
    check("total_charge", s*val("Lx")**3/2 == F(11008, 27))
    check("separation", 2*pl > F(".34"))
    y, z, L = val("Y"), val("Z"), val("Lx")
    # Classical Archimedean pi enclosure; verified by an alternating Machin sum.
    def atan(q, n):
        return sum(F((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(n))
    pa, pb = 16*atan(5, 4)-4*atan(239, 3), 16*atan(5, 5)-4*atan(239, 2)
    ha, hb = F(".15"), F(".16")
    check("frequency", ha < (2*pa/L)**2 < (2*pb/L)**2 < hb)
    check("shell_weight", slope/4 == bend/16 == F(1, 3))
    lower, upper = F("-.22"), F("-.18")
    ends = [4*h*(4*y*h+z) for h in (ha, hb)]
    check("symbol", y > 0 and lower < -z*z/(4*y) <= min(ends) and max(ends) < upper)
    ax, bx = val("alpha_X"), val("beta_X")
    den = val("M_X")**2+val("classii_mass_regularizer")
    aa, ab, bb = val("cJJ")*ax**2/den, val("cJK")*ax*bx/den, val("cKK")*bx**2/den
    check("floors", val("rho_regularizer") > 0 and val("classii_mass_regularizer") > 0)
    cap = F(".004")
    check("current_bound", min(aa, ab, bb) > 0 and (aa+2*ab+bb)*hb*grad/2 < cap)
    masses = [F(str(x)) for x in params["family_masses"]]
    m33 = masses[-1]+2*val("k_lock")/3
    m_trial = sum(masses)/3
    check("internal_bracket", m_trial == F(1, 30) and m33 == F(".17"))
    quart, sext = val("lambda")*(m4-1)/4, val("gamma")*(m6-1)/6
    check("potential_signs", quart < 0 < sext)
    low = upper/6 + quart*lo + sext*hi**2 + cap*hi
    high = (m33-m_trial)/2 + lower/6 + quart*hi
    check("test_poles", lo*low < F("-.003") and lo*high > F(".0022"))

    a, b, c, t, A, B, C, m, h, u, v, eps, rho = S.symbols(
        "a b c t A B C m h u v eps rho", real=True)
    D = 1+2*c*t+t**2
    check("pauli", S.expand((2*u*v)**2+(u*u-v*v)**2-(u*u+v*v)**2) == 0)
    check("centered", S.cancel(1-rho/(rho+eps)-eps/(rho+eps)) == 0)
    check("spectral_rotation", S.expand(m+2*t*c*m+t*t*h-m*D-(h-m)*t*t) == 0)
    poly = S.Poly(A*D**2+B*t*t*D+C, t)
    target = [A+C, 4*c*A, (2+4*c*c)*A+B, 2*c*(2*A+B), A+B]
    check("all_coefficients", all(S.expand(poly.nth(i)-x) == 0 for i, x in enumerate(target)))
    check("sign_order", S.expand(target[2]-(2*A+B)-4*c*c*A) == 0)
    check("wrong_pauli_weight", S.expand(A*D**2+B*t*t*D+C*D-poly.as_expr()) != 0)
    check("wrong_cosine_weight", slope != 4*F(2, 3))
    check("wrong_sign_detected", min(4*h*(4*y*h-z) for h in (ha, hb)) > 0)
    check("reservoir_orbit", S.expand((1-a*a+b*b)**2+(2*a*b)**2 -
          ((a*a+b*b-1)**2+4*b*b)) == 0)
    return dict(id="R-603", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                inherited_R593_checks=len(base["checks"]), checks=checks,
                moments=list(map(str, exact)), gap_upper_at_low=str(lo*low),
                gap_lower_at_high=str(lo*high), separation_squared_lower=str(2*pl),
                scope="Algebra for the untrimmed test and polynomial. See note for the exact sequence.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/SpatialStability.lean"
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
    print(f"SPATIAL-STABILITY: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

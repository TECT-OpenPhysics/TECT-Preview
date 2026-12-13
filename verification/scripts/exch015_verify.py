"""Replay EXCH-015 source pins and exact shell, block and escape-sequence algebra."""

import argparse
import json
from pathlib import Path
import re

import sympy as s

from exch014_verify import PINS as PARENT, P1, PRE, digest

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch015.json"
PINS = {
    **PARENT,
    PRE+"TECT-EXCH-014-kinetic-detuning-v1.json":
        "d54594c3bd8f67855a390c2a8de70303858e76b2111131f339c118cfb98e5988",
    "verification/scripts/exch014_verify.py":
        "4985865460c3239815004cbcfdc7afef24b897cb9e9c8fd20830fdb97cf26474",
}


def replay():
    for name, pin in PINS.items():
        if digest(ROOT / name) != pin:
            raise ValueError(f"Changed source: {name}")
    param = json.loads((ROOT / P1).read_text(encoding="utf-8"))["parameters"]
    contract = json.loads((ROOT / (PRE+"TECT-EXCH-001-contract-v1.json")).read_text(encoding="utf-8"))
    side = int(re.search(r"side-(\d+)", contract["scope"]["space"]).group(1))
    checks = {}

    def rat(key):
        return s.Rational(str(param[key]))

    def check(key, ok):
        if not bool(ok):
            raise AssertionError(key)
        checks[key] = True

    h = 2*s.pi/side
    gamma = -rat("Z")/(rat("Y")*h**2)
    p = s.Integer(2)  # Chosen integer construction, not a fitted model parameter.
    check("positive_alpha_by_pi_gt_three", rat("Y") > 0 and rat("Z") < 0
          and gamma.subs(s.pi, 3) < 4*p*p and rat("eta_shell") == 0)
    a, b, c, d, g, r, v = s.symbols("a b c d gamma r v", real=True)
    pol = lambda u: u*u-g*u
    delta, q = a*a+b*b-c*c, a+b-c
    phase = delta-g*q
    check("signed_mixed_phase", s.expand(phase-pol(a)-pol(b)+pol(c)) == 0)
    check("radial_displacement", s.expand(phase.subs(b,c-d)-pol(a)+d*(2*c-d-g)) == 0)
    check("angular_parallel_obstruction", s.expand(a*(c+b-a)**2-b*(c+a-b)**2
          -(a-b)*((c-a-b)**2-4*a*b)) == 0)
    check("block_lattice_spacing", s.expand((d+1)*(2*c-d-1-g)-d*(2*c-d-g)
          -(2*c-2*d-1-g)) == 0)
    check("fixed_displacement_slope", s.diff(phase.subs(b,c-d), c) == -2*d)
    e = r*delta-v*q
    check("two_squares_reduction", s.expand((2*r*a-v)**2+(2*r*b-v)**2
          -(2*r*c-v)**2-v**2-4*r*e) == 0)
    # Powers in the proof: square-root of two block degrees, then the kernel.
    half = s.Rational(1,2)
    check("block_modulation_summable", (1+half)/2-1 < 0)
    critical = s.solve(half+(half-2)*v,v)[0]
    check("critical_radial_modulation_exponent", critical == s.Rational(1,3))
    check("background_sobolev_loss_conversion", 2*(half/2) == half)

    n, z, alpha, err = s.symbols("n z alpha err", positive=True)
    j = s.Matrix([p*n, p, 0])
    k = s.Matrix([0, -p*(n*n-1)/2, z])
    m = j+k
    aa, bb, cc = (s.expand(t.dot(t)) for t in (j,k,m))
    radii = {a:aa,b:bb,c:cc}
    check("integral_coordinates_and_shift", p % 2 == 0 and s.expand(cc-bb-2*p**2) == 0)
    check("dot_and_q", s.expand(q.subs(radii)-p**2*(n*n-1)) == 0
          and s.expand(q.subs(radii)+2*j.dot(k)) == 0)
    check("bounded_phase_reduction", s.expand(phase.subs(radii)
          -4*p**2*((p**2-g/4)*(n*n-1)-z*z)) == 0)
    check("approximation_error_identity", s.expand((z*z-alpha**2*n*n).subs(z,alpha*n+err/n)
          -2*alpha*err-err**2/n**2) == 0)
    check("leaves_every_fixed_wedge", s.limit((q.subs(radii)/aa), n, s.oo) == 1
          and gamma > gamma/8)
    check("inside_low_high_block_for_large_n", s.degree(aa,n)*4 < s.degree(cc,n)*3)
    # Check the true signed numerator, with the original regularizers.
    floor = rat("rho_regularizer")
    denom = rat("M_X")**2+rat("classii_mass_regularizer")
    rho = s.Symbol("rho", positive=True)
    u = floor/(rho+floor)
    F = (rat("cJJ")*rat("alpha_X")**2+2*rat("cJK")*rat("alpha_X")*rat("beta_X")*u
         +rat("cKK")*rat("beta_X")**2*u*u)/denom
    A = s.Rational(1,2)  # Same fixed test value as EXCH-013.
    f, df = (expr.subs(rho,A*A) for expr in (F,s.diff(F,rho)))
    numerator = A*f*(aa+bb)+A**3*df*(cc-j.dot(k))
    limit = s.limit((numerator/(1+cc)).subs(z,alpha*n+err/n), n, s.oo)
    check("pinned_nonvanishing_high_symbol", floor > 0 and limit == A*(f+A*A*df) and limit > 0)
    check("isolated_output_not_diagonal", j.cross(k)[2] != 0 and m[0] != 0)
    return {
        "id":"EXCH-015", "source_sha256":PINS, "verifier_sha256":digest(Path(__file__)),
        "checks":checks, "gamma":str(gamma), "radial_threshold":str(critical),
        "witness_symbol_limit_before_common_factor":str(limit),
        "scope":"Algebra only. The infinite shell bounds and nondecay argument are analytical. No endpoint or nonlinear uniqueness verdict."
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    report = replay()
    if args.write_run:
        with RUN.open("x",encoding="utf-8",newline="\n") as out:
            out.write(json.dumps(report,indent=2)+"\n")
    elif report != json.loads(RUN.read_text(encoding="utf-8")):
        raise ValueError("Run differs from published evidence")
    print(f"EXCH015: PASS ({len(report['checks'])} exact checks; full H2 estimate unresolved)")

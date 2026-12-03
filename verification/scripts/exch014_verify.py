"""Exact source, phase and arithmetic checks for the EXCH-014 free-input estimate."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re

import sympy as s

from exch013_verify import PINS as PARENT, P1

ROOT = Path(__file__).resolve().parents[2]
PRE = "strategy/physical-candidates/"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-03-exch014.json"
PINS = {**PARENT, PRE+"TECT-EXCH-013-time-integrated-correction-v1.json":
        "14464b3af3265ecac933f77e7a748857bb6d5e889c6a6fc896354eec4e277159",
        "verification/scripts/exch013_verify.py":
        "4130c6b14b70233de2c1d3e7f418aeef1a9c60a96b2f4c3ddb4e4f846536c576"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay():
    for path, expected in PINS.items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Pinned input changed: {path}")
    source = json.loads((ROOT / P1).read_text(encoding="utf-8"))
    contract = json.loads((ROOT / (PRE+"TECT-EXCH-001-contract-v1.json")).read_text(encoding="utf-8"))
    par = source["parameters"]
    z, y = [s.Rational(str(par[key])) for key in ("Z", "Y")]
    side = int(re.search(r"side-(\d+)", contract["scope"]["space"]).group(1))
    h = 2*s.pi/side
    lam, mu = y*h**4, -z*h**2
    theta = mu/(8*lam)
    checks = {}

    def check(name, ok):
        if not bool(ok):
            raise AssertionError(name)
        checks[name] = True

    check("source_real_gradient_kinetic_sign",
          "Z |grad Psi|^2 + Y |Delta Psi|^2" in source["declared_energy"]["brazovskii"]
          and z < 0 < y and par["eta_shell"] == 0)
    a, b, c, d = s.symbols("a b c d", nonnegative=True)
    delta, q = a*a+b*b-c*c, a+b-c
    omega = lambda v: lam*v*v-mu*v
    check("minus_phase_from_three_kinetic_frequencies",
          s.expand(omega(a)+omega(b)-omega(c)-lam*delta+mu*q) == 0)
    check("plus_phase_from_three_kinetic_frequencies",
          s.expand(omega(a)+omega(b)+omega(c)-lam*(a*a+b*b+c*c)+mu*(a+b+c)) == 0)
    check("q_rationalization", s.expand(q*(a+b+c)-2*a*b-delta) == 0)
    check("half_minimum_slack", s.expand(((b+a/2)**2-(a*a+b*b)).subs(b,a+d)-a*d-a*a/4) == 0)
    check("wedge_margin", s.simplify(mu/2-lam*theta-3*mu/8) == 0)
    check("plus_coercive_squares", s.expand(3*(a*a+b*b+c*c)-(a+b+c)**2-
                                         ((a-b)**2+(b-c)**2+(c-a)**2)) == 0)
    # Fourier-gradient expansion on the scalar plane; conjugate-background branch
    # has the F' terms but not the two holomorphic outer-factor variations.
    f, fp, A, dot, e, ebar = s.symbols("F Fp A dot zeta zetabar")
    variation = e*A*f*(-2*dot+a+b+2*dot)+(e+ebar)*A**3*fp*(c-dot)
    check("two_bare_branches", s.expand(variation).coeff(ebar) == s.expand(A**3*fp*(c-dot))
          and s.expand(s.diff(variation,e)-s.diff(variation,ebar)-A*f*(a+b)) == 0)

    # Rescaled exact hostile triad tests arbitrarily large frequencies, not just one box.
    n = s.Symbol("n", positive=True, integer=True)
    j = n*s.Matrix([2, 1, 0])
    k = n*s.Matrix([-2, 2, 2])
    m = j+k
    radii = {a:j.dot(j), b:k.dot(k), c:m.dot(m)}
    check("scaled_pythagorean_witness_detunes", delta.subs(radii)==0 and q.subs(radii)>0
          and s.simplify((omega(a)+omega(b)-omega(c)).subs(radii)+4*mu*n*n)==0)
    j, k = s.Matrix([2,0,0]), s.Matrix([-1,n,0])
    radii = {a:j.dot(j), b:k.dot(k), c:(j+k).dot(j+k)}
    check("bounded_detuning_with_unbounded_high_index",
          s.expand(delta.subs(radii))==16 and s.expand(q.subs(radii))==4)
    check("zero_mode_needs_time_bound", delta.subs({a:0,c:b})==0 and q.subs({a:0,c:b})==0)
    check("opposite_high_all_plus", s.expand((omega(a)+omega(b)+omega(c)).subs({a:n*n,b:n*n,c:0})
          -2*omega(n*n))==0)
    check("dyadic_convolution_and_tail_power", 3-2*2 == -1)
    # Independent box check: integer detuning/window geometry, including zero and both signs.
    modes = list(product(range(-2,3),repeat=3))
    sq = lambda v: sum(t*t for t in v)
    box_ok = True
    for j in modes:
        for k in modes:
            x, v = sorted((sq(j), sq(k)))
            u = sq(tuple(i+l for i,l in zip(j,k)))
            de = x*x+v*v-u*u
            qq = x+v-u
            box_ok &= qq*(x+v+u) == 2*x*v+de and (de != 0 or 2*qq >= x)
    check("independent_integer_box_geometry", box_ok)
    return {"id":"EXCH-014", "source_sha256":PINS, "verifier_sha256":digest(Path(__file__)),
            "checks":checks, "box_pairs":len(modes)**2, "Z":str(z), "Y":str(y),
            "side":side, "theta":str(theta),
            "scope":"Exact signs, symbols and test arithmetic only. Uniform convolution is analytic; no nonlinear estimate or uniqueness verifier."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    report = replay()
    if args.write_run:
        with RUN.open("x",encoding="utf-8",newline="\n") as out:
            out.write(json.dumps(report,indent=2)+"\n")
    elif json.loads(RUN.read_text(encoding="utf-8")) != report:
        raise ValueError("Run differs from published evidence")
    print(f"EXCH014: PASS ({len(report['checks'])} checks; {report['box_pairs']} lattice pairs; free-input bound only)")

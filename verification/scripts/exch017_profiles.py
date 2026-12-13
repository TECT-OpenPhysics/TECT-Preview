"""EXCH-017: exact checks for the weak-profile proof; not a PDE simulation."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path

import sympy as s

from exch015_verify import P1
from exch016_endpoint import PINS as PARENT, RUN as OLD_RUN, digest, harness, replay as prior

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch017.json"
PINS = {
    **PARENT,
    "verification/lean/Tect/ExchangeProfile.lean":
        "dd42b52a11fc8469dab7cca51eebe33d6f1c378a3a9b2e867d3834fd80190da4",
    "claims/C6-SPACETIME-SIGNATURE/notes/profile-variation-261213-v1.0.tex.txt":
        "e8d024cae960438e2abcdb1f930e5d262c408c6e5a5b12b4ff073e3abbd0ed65",
    "claims/C6-SPACETIME-SIGNATURE/notes/profile-variation-261213-v1.0.pdf":
        "46869356fc9545ca3596bcf7c9f164fac0ed4b205060d460d3639cd4f853d5ce",
    "verification/scripts/exch016_endpoint.py":
        "d2f7932bc748655929eba741884b065453945025dbf292cc4d2bcf4d64bcefca",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch016-endpoint.json":
        "852ba06d776b8416d0ddc251f56b75557261bf2643b761bc9dd9504aad3924f1",
    "claims/C6-SPACETIME-SIGNATURE/notes/classii-weak-limit-261121-v1.0.tex.txt":
        "3c6919102f666d1d1f436f9500c6728166685a5afff0c81dc06ee2b463e3bdc1",
    "strategy/physical-candidates/TECT-EXCH-010-result-v1.json":
        "eba4f9878431cb427062f57fd5a53510f616b93469b46faba608141348945934",
    "strategy/physical-candidates/TECT-EXCH-013-time-integrated-correction-v1.json":
        "14464b3af3265ecac933f77e7a748857bb6d5e889c6a6fc896354eec4e277159",
    "strategy/physical-candidates/TECT-EXCH-016-result-v1.json":
        "116f5acd1cd8ca0cfd235ae86b96a2cd2165fb664637d5db0911ee98b911458f",
}


def replay():
    checks = {}

    def check(key, ok):
        if not bool(ok):
            raise AssertionError(key)
        checks[key] = True

    for path, expected in PINS.items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Changed source: {path}")
    old = json.loads(OLD_RUN.read_text(encoding="utf-8"))
    old.pop("partial_lean")
    check("inherited_spatial_replay", old == prior())
    # Derive the powers from the R-586 incidence cost, not the integrated result.
    graph = F(old["biclique_power"])/2
    mask, radial = F(5, 12), F(3, 4)
    weight = (1+radial)/2
    time_gain, loss = 1-graph, mask*graph
    absolute, signed = 1/weight, loss/weight
    check("summable_kernel", 0 < graph < 1 and time_gain == F(3, 8))
    check("worst_slot", absolute == F(8, 7) and 1-absolute*weight == 0)
    check("weak_tail", 1-F(3, 2)*weight == -F(5, 16))
    check("instantaneous", signed == F(25, 84) and 0 < loss < 1)
    check("joint_interpolation", 2-loss == F(167, 96) < 2)
    param = json.loads((ROOT / P1).read_text(encoding="utf-8"))["parameters"]

    def rat(key):
        return s.Rational(str(param[key]))

    floor = rat("rho_regularizer")
    den = rat("M_X")**2 + rat("classii_mass_regularizer")
    f0 = rat("cJJ")*rat("alpha_X")**2/den
    f1 = rat("cJK")*rat("alpha_X")*rat("beta_X")/den
    f2 = rat("cKK")*rat("beta_X")**2/den
    rho = s.Symbol("rho", positive=True)
    y = floor/(floor+rho)
    form = f0+2*f1*y+f2*y**2
    df = s.diff(form, rho)
    zero = form.subs(rho, 0)
    check("positive_and_decreasing", min(floor, f0, f1, f2) > 0)
    check("unique_preparation", f0 < 2*zero/3 < zero)
    check("positive_combination", f0 > f2 and
          s.cancel(form+rho*df-f0-2*f1*y**2-f2*y**2*(2*y-1)) == 0)
    taylor = s.Rational(1, 2)  # Test base, not the preparation.
    check("nonvanishing_multiplier", (14*taylor*form+12*taylor**3*df).subs(rho, taylor**2)>0)
    # Reconstruct B in the real e,f,e3 frame at the prepared mean.
    e, f, z = (s.Matrix(v) for v in ([1,1,0], [1,-1,0], [0,0,1]))
    e, f = e/s.sqrt(2), f/s.sqrt(2)
    pauli = [s.Matrix([[0,1,0],[1,0,0],[0,0,0]]),
             s.Matrix([[0,-s.I,0],[s.I,0,0],[0,0,0]]), s.diag(1,-1,0)]
    directions = [p*e for p in pauli]
    check("complex_sign", directions == [e,-s.I*f,f])
    frame = s.Matrix.hstack(e, f, z)
    cmat = s.zeros(3)
    for v in directions:
        density = (e.H*v)[0]
        value = 2*zero/3 if density else zero
        cmat += 2*value*v*v.H  # complex-linear part divided by amplitude squared
    beta = 2*(2*zero/3)
    check("complex_linear_speeds", frame.H*cmat*frame == s.diag(beta,3*beta,0))
    check("translation_seed", (s.I*f[0])*(2*e[0])*(2*f[0]) == s.I*s.sqrt(2))
    # Independently expand the vector construction before using Pell reduction.
    J, K = s.Matrix([2,1,1]), s.Matrix([-2,2,0])
    n = J.cross(K)/2
    norm = lambda v: v.dot(v)
    check("integer_normal", n == s.Matrix([-1,-1,3]) and norm(n) == 11)
    u, v, x, l, d, g = s.symbols("u v x l d g", real=True)
    rotate = lambda r: u*r+v*n.cross(r)
    j, k = rotate(J)+l*n, rotate(K)+d*n
    q = u**2+norm(n)*v**2
    a, b, c = [s.expand(norm(p)) for p in (j,k,j+k)]
    check("three_radii", [a,b,c] == [s.expand(r) for r in
          (6*q+11*l**2,8*q+11*d**2,10*q+11*(l+d)**2)])
    check("lattice_gram", norm(J)*norm(K)-J.dot(K)**2 > 0)
    check("multiplier_dot", s.expand((c-j.dot(k)).subs({l:0,d:0})-12*q) == 0)
    check("pell_unit", s.expand((24*x+115*l)**2-23*(5*x+24*l)**2-x**2+23*l**2)==0)
    pol = lambda r: r*r-g*r
    phase = pol(a)+pol(b)-pol(c)
    offset = 121*(l**4+d**4-(l+d)**4)+22*g*l*d
    diff = (phase-offset+4*g*q).subs(d, x-5*l)
    check("full_mixed_phase", s.expand(diff+44*(x**2-23*l**2)*q)==0)
    check("residual_rotation", s.expand(a+3*b-3*c+22*l*(l+3*d))==0)
    check("input_order", norm(J)<norm(K))
    check("positive_target_and_nonzero_shift", 4**2 < 23 < 5**2 and 3**2*23 > 14**2
          and rat("Z") < 0 < rat("Y"))
    check("rounding_vs_mask", F(1,2)<2*mask and radial<1)
    # Time window S^(-tau). Check sign of IBP and scale separation.
    tau = F(4,5)
    check("two_time_scales", F(1,2)<tau<1)
    t, r, w = s.symbols("t r w", real=True)
    kernel0 = t-r
    check("boundary_sign", s.simplify(s.diff(kernel0*s.exp(s.I*w*r),r)
          -(s.I*w*kernel0-1)*s.exp(s.I*w*r)) == 0)
    # Omega has negative sign: a+3b-3c=-22*l*(l+3*d) and 3*sqrt(23)>14.
    om = -22*(1+3*(s.sqrt(23)-5))
    check("leading_imaginary_sign", s.im((-s.I)*s.I*(-1/(s.I*om))) < 0)
    err = max(-2,-tau,2-3*tau)
    main = 2+2-6-1-tau
    derr = 2+2-6+err-2*tau
    tail = -(1+time_gain)*tau-2-tau
    check("seed_error", err == -F(2,5))
    check("separated_error", derr == -4 < main)
    check("unseeded_tail", tail == -F(39,10) < main)
    check("quadratic_obstruction", main+4 == F(1,5) > 0)
    check("joint_not_refuted", 2-6-tau < -4)
    powers = dict(time_gain=time_gain, absolute=absolute, signed=signed, joint=2-loss,
                  seed_error=err, main=main, derivative_error=derr, tail=tail, ratio=main+4)
    return dict(id="R-587",source_sha256=PINS,verifier_sha256=digest(Path(__file__)),
                checks=checks,powers={k:str(v) for k,v in powers.items()},
                scope="Algebra only. Analytic estimates and separated-slot argument in note.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/ExchangeProfile.lean"
    r = harness.run(cache,Path.home()/".elan")
    keep = ("compiler_version","toolchain","source_sha256","package_revisions","declarations","exit_code")
    return {key:r[key] for key in keep}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache",type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    report = replay()
    if args.write_run:
        if args.lean_cache is None:
            p.error("A fresh Lean run is required at issuance")
        report["partial_lean"] = kernel(args.lean_cache.resolve())
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(report, indent=2)+"\n")
    else:
        issued = json.loads(RUN.read_text(encoding="utf-8"))
        lean = issued.pop("partial_lean")
        if report != issued:
            raise ValueError("Changed algebra run")
        if args.lean_cache and lean != kernel(args.lean_cache.resolve()):
            raise ValueError("Changed Lean replay")
    print(f"EXCH017: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

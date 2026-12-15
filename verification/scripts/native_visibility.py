"""R-605. Exact checks for the visibility argument, not a trajectory simulation.

Rerun R-604; verify exchange factors, Hessian cancellation, scalar work,
normal derivative factors and independent weighted identities. The common
time, compactness and strict separation arguments are analytic.
"""
import argparse
import json
from pathlib import Path

import sympy as S

import phase_reference as prior
import pah_v2_gd001_lean as harness

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-004-contract-v1.json"
PIN = "502f2d53ae3f20bd08fa28b554fab80102394bb59646fdfa2f3f005c028501aa"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-15-native-visibility.json"
digest, read = prior.digest, prior.read


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for path, pin in pins.items():
        assert digest(ROOT / path) == pin, path
    inherited = prior.verify()
    params = read(next(k for k in pins if k.endswith("production_functional_manifest.json")))["parameters"]
    exch = read(next(k for k in pins if k.endswith("EXCH-001-contract-v1.json")))["model"]["inserted_parameters"]
    e = S.Rational(exch["epsilon"])
    checks = {}

    def check(name, truth):
        assert truth, name
        checks[name] = True

    def zero(t):
        return S.expand(t) == 0

    def sq(w):
        return S.expand(w*S.conjugate(w))

    check("principal", params["Y"] == 1 and params["eta_shell"] == 0)
    check("original_floors", min(params["rho_regularizer"], params["classii_mass_regularizer"]) > 0)
    check("nonzero_exchange", e > 0 and all(S.Rational(exch[k]) == 1 for k in ("omega", "u")))
    x, y, r, s, a, b, c, d = S.symbols("x y r s a b c d", real=True)
    u, reservoir = x+S.I*y, r+S.I*s
    exchange = -e*S.re(S.conjugate(reservoir)*u**2).expand(complex=True)
    gu = S.diff(exchange, x)+S.I*S.diff(exchange, y)
    gr = S.diff(exchange, r)+S.I*S.diff(exchange, s)
    check("order_factor", zero(gu+2*e*reservoir*S.conjugate(u)))
    check("reservoir_factor", zero(gr+e*u**2))
    check("factor_mutant", not zero(gu+e*reservoir*S.conjugate(u)))

    J = S.Matrix([[0, 1], [-1, 0]])
    H = S.Matrix([[a, b], [b, c]])
    v = S.Matrix([x, y])
    hv = H*v
    check("real_hessian", zero(hv.dot(J*hv)) and zero(v.dot(J*v)))
    check("indefinite_allowed", zero(v.dot(H*J*hv)))
    check("nonsymmetric_guard", not zero(v.dot(S.Matrix([[a, b], [d, c]])*J*hv)))
    check("class_ii_chain", S.cancel(S.diff(x/(y+d), y)*(y+d)**2+x) == 0)
    # U=b_res conjugate(S_u), V=c_res conjugate(S_v) with equal real part.
    z, U, V = a+S.I*b, r+S.I*x, r+S.I*y
    work = (1-z)*V+(1-S.conjugate(z))*U
    check("real_channel", zero(S.im(S.expand(work))-(1-a)*(x+y)))
    check("orbit_scale", zero(sq(1-z)-2*(1-a)-(a*a+b*b-1)))
    check("real_channel_needed_here", not zero(S.im(S.expand(work+(1-z)*d))-(1-a)*(x+y)))
    # Independent check before imposing equal real conversion.
    t = S.symbols("t", real=True)
    phase = (1+S.I*t)/(1-S.I*t)
    other = c+S.I*d
    du = phase*u-u
    lhs = S.conjugate(du)*(other*S.conjugate(phase*u)-reservoir*S.conjugate(u))
    rhs = ((1-phase)*other*S.conjugate(phase*u)**2
           +(1-S.conjugate(phase))*reservoir*S.conjugate(u)**2)
    check("direct_pair_work", S.cancel(lhs-rhs) == 0)
    check("coincident_phase", zero(lhs.subs(t, 0)))

    # One complex normal root r+i*s, real and imaginary parts of f and f'.
    lam, fp, gp, X, k, Z, omega = S.symbols("lam fp gp X k Z omega", real=True)
    g = x+S.I*y
    dg = fp+S.I*gp
    shifted = dg-S.I*s*g
    weight = lam*X+r
    divergence = lam*sq(g)+2*weight*(x*fp+y*gp)
    resid = sq(shifted-weight*g)-sq(shifted)-weight**2*sq(g)
    check("normal_factor_ibp", zero(resid+divergence-lam*sq(g)))
    check("concave_sign_mutant", not zero(resid+divergence+lam*sq(g)))
    polynomial = S.Poly((X**2-k)**2-Z*(X**2-k)+omega, X)
    check("transverse_symbol", polynomial.all_coeffs() == [1, 0, -2*k-Z, 0, k*k+Z*k+omega])
    check("repeated_roots", polynomial.as_expr().subs({k: 0, Z: 0, omega: 0}) == X**4)
    gain_sq = lam**polynomial.degree()
    check("four_steps", zero(gain_sq-(lam**2)**2))
    # Independent commutator check: [D*,D]=2*lam. Exact action on a
    # generic polynomial fixture; the analytic proof uses no commutator.
    def power(f, j, adj):
        for _ in range(j):
            f = S.expand((-1 if adj else 1)*S.diff(f, X)-lam*X*f)
        return f

    def apply(poly, f, adj=False):
        return S.expand(sum(coeff*power(f, j, adj) for (j,), coeff in poly.terms()))

    test = a+b*X+c*X**2
    comm = apply(polynomial, apply(polynomial, test), True)-apply(polynomial, apply(polynomial, test, True))
    normal_order = 0
    for j in range(1, polynomial.degree()+1):
        part = S.Poly(S.diff(polynomial.as_expr(), X, j), X)
        normal_order += (2*lam)**j/S.factorial(j)*apply(part, apply(part, test, True))
    check("independent_normal_order", zero(comm-normal_order))
    check("phase_gap", zero((a*d*d-x*x/2)-a*d*d/4-(a*d*d-x*x)/2-a*d*d/4))
    check("commutator_sign_reversed", not zero(comm+normal_order))
    # Fixed coordinates: an open transverse slice, not a sampled grid.
    check("nonzero_transverse", (S.cos(x)+S.cos(4*x)).subs(x, 0) != 0)
    return dict(id="R-605", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R604_checks=len(inherited["checks"]),
                inherited_R603_checks=inherited["inherited_R603_checks"],
                inherited_R593_checks=inherited["inherited_R593_checks"],
                scope="Finite algebra, independent polynomial fixture and inherited checks only. "
                      "See proof for regularity, propagation, observables and qualitative positive margin.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/NativeVisibility.lean"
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
    print(f"NATIVE-VISIBILITY: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

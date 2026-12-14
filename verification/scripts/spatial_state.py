"""R-602. Exact finite local-register obstruction and state identities.

Run directly to compare against the issued report. The analytic continuation
and implicit function arguments are in the note; no sampled orbit is used.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import sympy as S

import geo002_growth as growth
import pah_v2_gd001_lean as harness

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-001-contract-v1.json"
PIN = "50fcfc03046a0044798f5a528848c81b5460b652df0574a5fcb59a10b250d3c3"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-14-spatial-state.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def direct_energy(C):
    """Independent constrained potential expansion, no Hessian assembly."""
    A, q, b, p, r, e, L, g, mu, k, d, h, c = S.symbols("A q b p r e L g mu k d h c")
    R = mu-L*p-g*p**2+2*e*r  # R+m at stationarity
    V = R*A*q/2+L*(A*q)**2/4+g*(A*q)**3/6+b**2*q**2/2+b**4*q**4/4-e*A*b*q**2
    f = V.subs({q: 1, A: p+2*r**2-2*b**2})
    avg = (1+h**2)/2  # delta^2 in <q>
    A2 = -p*avg - 2*r**2*(2*avg+2*h**2)
    loc = (V.diff(A)*A2+V.diff(q)*avg+V.diff(q, 2)*h**2).subs({A: p, b: r, q: 1})
    radial = c**2*f.diff(b, 2).subs(b, r)/2
    direct = radial + loc + p*d*avg/2 + p**2*k*h**2*C
    X = p*d+2*p**2*(L+2*g*p)+4*p**2*k*C-8*e*p*r+4*r**2*(1+3*r**2-2*mu)
    curv = 8*r**2*(L+2*g*p)+8*e*r+1+3*r**2-2*mu
    station = (1+r**2-e*p/r)/2
    assert S.cancel(f.diff(b).subs({b: r, mu: station})) == 0
    residual = (direct - (c**2*curv/2+(p*d+h**2*X)/4)).subs(mu, station)
    assert S.cancel(residual) == 0
    assert S.cancel(residual + p*d/4) != 0  # missing cosine normalization
    return True


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for path, pin in pins.items():
        assert digest(ROOT / path) == pin, path
    parent = read(growth.CONTRACT.replace("contract", "result"))["evidence_sha256"]
    for script in (growth, growth.secondary):
        path = Path(script.__file__)
        assert digest(path) == parent[path.relative_to(ROOT).as_posix()]
    base = growth.replay()  # recheck the actual stationary point and X,Y inputs
    assert all(base["checks"].values())
    params = read(next(s for s in pins if s.endswith("production_functional_manifest.json")))["parameters"]
    def value(key):
        return S.Rational(str(params[key]))
    p, r, e, d, h, t, w, u, v, a, b, U = S.symbols(
        "p r e d h t w u v a b U", real=True)
    checks = {}

    def check(name, cond):
        if not cond:
            raise AssertionError(name)
        checks[name] = True

    def zero(name, expr):
        check(name, S.cancel(S.expand(expr)) == 0)

    # Exact inequalities: 0 < pi < 4. No use of a sampled bifurcation.
    check("dispersion_negative", value("Y") > 0 and
          value("Z")+value("Y")*(8/value("Lx"))**2 < 0)
    check("stationary_inputs", base["checks"]["root"] and base["checks"]["convex"])
    ax, bx = value("alpha_X"), value("beta_X")
    M2 = value("M_X")**2+value("classii_mass_regularizer")
    floor = value("rho_regularizer")
    j = floor/(p+floor)
    C = U**2*(value("cJJ")*ax**2+2*value("cJK")*ax*bx*j+value("cKK")*bx**2*j**2)/M2
    check("direct_energy", direct_energy(C))
    tangent = S.Matrix([-v, u, 0])
    check("imaginary_pauli", tangent*tangent.T*S.Matrix([u, v, w]) == S.zeros(3, 1))
    zero("pauli_sum", (2*u*v)**2+(u**2-v**2)**2-(u**2+v**2)**2)
    zero("locked_psi", (d+4*e*r)*a-2*e*a*2*r-d*a)
    zero("locked_chi", (e*a*a/r)*2*r-2*e*a*a)
    alpha = p/(p+floor)
    zero("current_two_forms", C - U**2*(value("cJJ")*ax**2 +
         2*value("cJK")*ax*bx*(1-alpha)+value("cKK")*bx**2*(1-2*alpha+alpha**2))/M2)
    check("wrong_charge_weight", S.expand((d+4*e*r)*a-2*e*a*r-d*a) != 0)
    qp = 1+(h+S.I)*t*w
    qm = S.conjugate(qp)
    q = S.expand(qm*qp)
    zero("conversion_pair", (b*qm**2)*(a*qp)**2-b*a**2*q**2)
    zero("zeroth_reservoir", (b*qm**2)*(b*qp**2)-b**2*q**2)
    zero("booster", S.im(S.expand(qm*qp.diff(w)))-t)
    zero("momentum_density", S.im(S.expand((b*qm**2)*(b*qp**2).diff(w))) - 2*b**2*q*t)
    zero("global_gradient", S.diff(q, w)-2*t*(h+(1+h**2)*t*w))
    zero("contrast_rate", (2*p*h)*(2*p*d)/2-2*h*p**2*d)
    check("pure_imaginary_null", (2*h*p**2*d).subs(h, 0) == 0)
    check("wrong_half", S.expand(2*h*p**2*d-(2*p*h)*(2*p*d)) != 0)
    # Orthogonality of a nonzero complex component and its unit-phase tangent.
    m, n, A, B = S.symbols("m n A B", real=True)
    zero("tangent_identity", (m*A+n*B)**2+(m*B-n*A)**2-(m*m+n*n)*(A*A+B*B))
    zero("derivative_of_square", S.im(S.expand((m-S.I*n)**2*2*(m+S.I*n)*(A+S.I*B)))
         - 2*(m*m+n*n)*(m*B-n*A))
    zero("momentum_shift", (p*t+2*r**2*t)/2-(p/2+r**2)*t)
    check("wrong_reservoir_weight", S.expand((p*t+4*r**2*t)/2-(p/2+r**2)*t) != 0)
    # Dark vector: trace W alone loses the phase of the reservoir.
    dark = S.Matrix([1, S.I, 0])
    pair = dark*dark.T
    check("trace_insufficient", pair.trace() == (S.I*pair).trace() and pair != S.I*pair)
    for axis in range(3):
        support = {tuple(i if k == axis else 0 for k in range(3)) for i in (-1, 0, 1)}
        pair = {tuple(i+j for i, j in zip(a0, b0)) for a0 in support for b0 in support}
        check(f"axis_{axis}", all(max(map(abs, v0)) <= 2 and sum(i*i for i in v0) != 8
                                  for v0 in support | pair))
    return dict(id="R-602", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                inherited_R593_checks=len(base["checks"]), checks=checks,
                scope="Exact local algebra and input signs. See note for existence, separation and flow.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/SpatialState.lean"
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
    print(f"SPATIAL-STATE: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

"""R-611. Static identities and hostile checks; no future data as inputs.

Finite fixtures do not instantiate the full phase-space polynomial search.
"""
import argparse
from itertools import product
import json
from math import factorial
from pathlib import Path

import sympy as S

import edge_current as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-010-contract-v1.json"
PIN = "7dddfbec712d46077cfacb622927184fabbd2199bb37ea7555fae932feea01f7"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-15-bounded-band.json"
digest, read = prior.digest, prior.read


def beat(q, lam, r, delta):
    """Sum all signed triples, then differentiate the +z density beat."""
    modes = {(0, 2): r, (q, lam): delta, (-q, 3-lam): delta}
    out = {}
    for i, j, k in product(modes, repeat=3):
        label = tuple(a-b+c for a, b, c in zip(i, j, k))
        if max(map(abs, label)) <= q:
            out[label] = out.get(label, 0)-S.I*modes[i]*modes[j]*modes[k]
    # Linear and pair sources occupy only old labels, none separated by +z.
    assert all((y, z+1) not in modes for y, z in modes)
    return S.expand(sum(v*(out.get((y, z+1), 0)+S.conjugate(
        out.get((y, z-1), 0))) for (y, z), v in modes.items()))


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for file, expected in pins.items():
        assert digest(ROOT / file) == expected, file
    inherited = prior.verify()
    params = read(next(f for f in pins if f.endswith("/production_functional_manifest.json")))["parameters"]
    model = read(next(f for f in pins if f.endswith("/TECT-EXCH-001-contract-v1.json")))["model"]
    R, I = S.Rational, S.I
    val = lambda k: R(str(params[k]))
    checks = {}

    def check(name, truth):
        assert truth, name
        checks[name] = True

    e = R(model["inserted_parameters"]["epsilon"])
    check("model", e == R(1, 16) and val("Y") == 1 and not val("eta_shell")
          and all(R(model["inserted_parameters"][x]) == 1 for x in ("omega", "u")))
    check("floors", val("rho_regularizer") > 0 and val("classii_mass_regularizer") > 0)
    check("positive_sextic", val("gamma") > 0)
    r, delta, p, h, t = S.symbols("r delta p h t", positive=True)
    charge = R(11008, 27)/val("Lx")**3
    check("level", charge < 1 and charge/2 + charge**2/4 < 1)
    check("balanced", S.expand((p-4*delta**2)/2+r**2+2*delta**2-p/2-r**2) == 0)

    for q in (8, 18, 32):
        check(f"edge_{q}", beat(q, q, r, delta) == I*r**2*delta**2)
        check(f"inside_{q}", beat(q, q-1, r, delta) == 0)
        # Every low mode has transverse sum zero. Check the shear rule
        # for signed counts; no inference from finite degree to all orders.
        labels = [(q, q), (-q, 3-q), (0, 2)]
        check(f"shear_{q}", all(
            sum(v*y for v, (y, z) in zip(c, labels)) != 0 or
            sum(v*z for v, (y, z) in zip(c, labels)) ==
            sum(v*(z-y//q) for v, (y, z) in zip(c, labels))
            for c in product(range(-4, 5), repeat=3)))
        check(f"slices_{q}", all(
            len(set(range(-q+k, q+k+1))-set(range(-q, q+1))) == min(abs(k), 2*q+1)
            for k in range(-3*q, 3*q+1)))

    # Independent differentiation of centered polynomial averages.
    x = S.Symbol("x")
    for order in (1, 2, 4):
        a = h/order
        poly = t**(order+2)+3*t**2-t
        lhs, rhs = poly, poly
        for _ in range(order):
            lhs = S.expand(S.integrate(lhs.subs(t, t+x), (x, -a, a))/(2*a))
            rhs = S.expand((rhs.subs(t, t+a)-rhs.subs(t, t-a))/(2*a))
        check(f"difference_{order}", S.expand(lhs.diff(t, order)-rhs) == 0)

    # Synthetic scale controls, not constants or trajectories for EXCH.
    for m in (2, 3, 5):
        n = m*m
        a, D = h/m, m/h
        check(f"variance_{m}", S.simplify(n*S.integrate(x*x, (x, -a, a))/(2*a)-h*h/3) == 0)
        check(f"gain_{m}", S.simplify(3*D*t/n-3*t/(m*h)) == 0)
        check(f"factorial_{m}", factorial(n)*3**n >= n**n)
        # Fixture B=T=h=1, eta=1/8, normalized complex errors aligned.
        eta = R(1, 8)
        weights = [R(m**j, factorial(j)) for j in range(n)]
        xi = eta/(8*sum(weights))
        check(f"quantization_{m}", 2*sum(w*(xi+xi) for w in weights) < eta)
        check(f"remainder_{m}", (2*R(m**n, factorial(n)) < eta) == (m in (3, 5)))
    return dict(id="R-611", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R610_checks=len(inherited["checks"]),
                scope="Exact algebra and signed convolution controls; not a production sensor synthesis.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/BoundedBand.lean"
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
    print(f"BOUNDED-BAND: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

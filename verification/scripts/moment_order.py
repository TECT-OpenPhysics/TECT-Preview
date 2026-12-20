"""R-612. Exact moment-order checks; no simulated trajectories or fitted data."""
import argparse
from itertools import permutations, product
import json
from math import comb
from pathlib import Path

import sympy as S

import bounded_band as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-20"
__version_issued__ = "2026-12-20"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-011-contract-v1.json"
PIN = "7e14979b34788a3deb9607a61964f8b7641b763b024b91b5c263bd265e8818f2"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-20-moment-order.json"
digest, read = prior.digest, prior.read


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    for file, expected in read(CONTRACT)["source_sha256"].items():
        assert digest(ROOT / file) == expected, file
    inherited = prior.verify()
    checks = {}

    def check(name, truth):
        assert truth, name
        checks[name] = True

    # Equal first four powers, fifth-power sign and direct real/imaginary acceleration.
    order = 5
    weights = [(-1)**j*comb(order, j) for j in range(order+1)]
    norm = sum(max(c, 0) for c in weights)
    r, h, a, t, c, e = S.symbols("r h a t c e", real=True)
    R = S.Rational

    def delta(f):
        return S.expand(sum(w*f(j) for j, w in enumerate(weights))/S.Integer(norm))

    for k in range(order):
        check(f"translated_{k}", delta(lambda j: (r+j*h)**k) == 0)
    signal = delta(lambda j: (r+j*h)**order)
    check("translated_fifth", signal == -S.factorial(order)*h**order/norm)
    b = r-S.I*t*(r+r**3-e*a)
    rhs = -S.I*((1+b*S.conjugate(b))*b-e*(a-2*S.I*t*c))
    acc = S.expand(rhs.diff(t).subs(t, 0))
    check("acceleration", S.expand(acc+(1+r**2)*(r+r**3-e*a)-2*e*c) == 0)
    check("fixed_time_seed", delta(lambda j: acc.subs(r, r+j*h)) == -signal)
    check("wrong_sign_rejected", signal != 0 and signal != -signal)

    # Independent correction by interpolation of cardinal polynomials.
    # Integer fixtures test algebra only, not small eta or actual EXCH states.
    for degree, radius in ((4, 10), (6, 10), (10, 100)):
        nodes = [radius*j for j in range(1, degree+2)]
        mat = S.Matrix([[x**k for x in nodes] for k in range(degree+1)])
        rhs = S.Matrix([-delta(lambda j: j**k) for k in range(degree+1)])
        sol = mat.inv()*rhs
        dual = [-delta(lambda j: S.prod(R(j-y, x-y) for y in nodes if y != x))
                for x in nodes]
        check(f"interpolation_{degree}", S.Matrix(dual) == sol)
        check(f"split_mass_{degree}", sum(sol) == 0)
        check(f"restored_{degree}", mat*sol == rhs)
        check(f"quintic_erased_{degree}", (sum(v*x**5 for v, x in zip(sol, nodes))
              + delta(lambda j: j**5) == 0) == (degree >= 5))
        if degree >= 5:
            check(f"missing_atom_{degree}", sol[-1] != 0)
    # Permutation expectations (including mixed coordinates); with replacement
    # would give a different Gram matrix even for the first two sites.
    plus, minus = [[j for j, w in enumerate(weights) for _ in range(max(0, sign*w))]
                   for sign in (1, -1)]
    for powers in ((4,), (1, 3), (2, 2), (1, 1, 2), (1, 1, 1, 1), (5,)):
        sums = [sum(S.prod(x**k for x, k in zip(row, powers))
                    for row in permutations(law, len(powers))) for law in (plus, minus)]
        check("permutation_"+"".join(map(str, powers)), (sums[0] == sums[1]) == (sum(powers) < 5))
    check("replacement_not_identical", sum(x*y for x, y in permutations(plus, 2))*len(plus)
          != sum(plus)**2*(len(plus)-1))
    # All nonconstant monomials up to four in a two-coordinate grid fixture.
    x, y = S.symbols("x y")
    basis = [x**i*y**j for i, j in product(range(5), repeat=2) if 0 < i+j <= 4]
    for width in (3, 4):
        rows = [[f.diff(v).subs({x: i, y: j}) for f in basis]
                for i, j in product(range(width), repeat=2) for v in (x, y)]
        check(f"gradient_rank_{width}", (S.Matrix(rows).rank() == len(basis)) == (width == 4))
    # Walsh multilinear example with interactions, constants and cancellation.
    coef = {(): 1, (0,): 1, (1,): 3, (0, 1): -2, (0, 1, 2): 4}
    mass = lambda tab, shift: sum((len(k) if shift else 1)*v*v for k, v in tab.items())
    for j in range(3):
        restricted = []
        for sign in (-1, 1):
            child = {}
            for supp, v in coef.items():
                key = tuple(k for k in supp if k != j)
                child[key] = child.get(key, 0)+v*(sign if j in supp else 1)
            restricted.append(child)
        influence = sum(v*v for k, v in coef.items() if j in k)
        for shift in (0, 1):
            check(f"freeze_{j}_{shift}", sum(mass(tab, shift) for tab in restricted)
                  == 2*(mass(coef, shift)-shift*influence))
    for d in (1, 4, 9):
        k0 = 2*d*d
        check(f"masks_{d}", all((k//(k//d), (2*k)//(k//d)) == (d, 2*d)
                               for k in range(k0, k0+5*d)))
    check("small_box_alias", (2*7)//(7//4) != 2*4)
    check("gap", 1-2*5*R(1, 20) > 2*R(1, 8))
    return dict(id="R-612", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R611_checks=len(inherited["checks"]),
                scope="Exact identities and hostile fixtures, not the complete analytic proof.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/MomentOrder.lean"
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
    print(f"MOMENT-ORDER: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

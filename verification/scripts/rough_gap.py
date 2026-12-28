"""Matched rough gap: exact identities, not a PDE solver."""
import argparse
import json
from pathlib import Path

import sympy as S
import fixed_limit as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-28"
__version_issued__ = "2026-12-28"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-020-contract-v1.json"
PIN = "e7b52cb184130460de124f545d883465ea175af97f7ec8f0bb193f777cbccfe7"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-28-rough-gap.json"
read, digest = prior.read, prior.digest


def moment_test(spec, check):
    # Frequencies in (y,z) units. Formal phase variables encode both signs.
    z, w, a, c = S.symbols("z w a c", nonzero=True)
    B = {(i*d, j*d): c*amp*phase**d/2 for d in (-1, 1)
         for i, j, amp, phase in [(1, 0, 1, S.Integer(1)), (0, 1, 1, S.Integer(1)),
                                  (1, 1, 1, z), (1, -1, a, w)]}
    A = {(3*d, 3*d): z**(3*d)/2 for d in (-1, 1)}
    mul = prior.prior.multiply
    dc = lambda f: S.expand(f.get((0, 0), S.Integer(0)))
    check("base_variance", S.expand(dc(mul(B, B))-c**2*(3+a**2)/2) == 0)
    check("orthogonal_corrector", dc(mul(B, A)) == 0 and dc(mul(A, A)) == S.Rational(1, 2))
    check("uniform_transversality", S.expand(4*dc(mul(mul(B, B), mul(B, A)))-c**3/2) == 0)
    support = set(B) | set(A)
    sums = {tuple(x+y+z for x, y, z in zip(i, j, k))
            for i in support for j in support for k in support}
    for m in spec["inputs"]["probe_m"]:
        check(f"cubic_overlap_{m}", ((m, m) in sums) == (m == 9))
    for M, N in spec["inputs"]["probe_bands"]:
        modes = support | {(10, 10), (-10, -10), (20, 20), (-20, -20)}
        products = {(a+x, b+y) for a, b in modes for x, y in modes}
        check(f"low_record_{M}_{N}", all(max(abs(x), abs(y))*N > M
              for x, y in modes | (products-{(0, 0)})))
        check(f"visible_if_M_equals_N_{N}", (1, 0) in modes)
    # Fourth moment for a block of cosines, before n^(-3/4) scaling.
    for n in (1, 2, 7, 16):
        block = {(d*k,): S.Rational(1, 2) for d in (-1, 1) for k in range(2, n+2)}
        square = mul(block, block)
        check(f"block_{n}", 0 < mul(square, square)[(0,)] <= S.Rational((2*n)**3, 16))


def identities(check):
    # Direct quartic Taylor expansion, no small-amplitude series.
    x, y, u, v = S.symbols("x y u v", real=True)
    s, p, a = x*x+y*y, u*u+v*v, x*u+y*v
    rem = ((p+2*a+s)**2-p**2)/4-p*a
    check("positive_remainder", S.expand(rem-s*s/12-3*(a+s/3)**2/2-(u*y-v*x)**2/2) == 0)
    # Symmetry check on a complex pair, testing an incorrect charge as well.
    e = S.symbols("e")
    H = p**2/4-e*(u*(x*x-y*y)+2*v*x*y)
    X = S.Matrix([x, y, u, v])
    G = S.Matrix([H.diff(i) for i in X])
    A = G.jacobian(X)
    J = S.diag(*([S.Matrix([[0, 1], [-1, 0]])]*2))
    R = J*S.diag(1, 1, 2, 2)
    check("gauge", S.expand(G.dot(R*X)) == 0 and (A*R*X-R*G).expand() == S.zeros(4, 1))
    check("wrong_weight", S.expand(G.dot(J*X)) != 0)
    check("pure_addition", S.expand((s/2+p)*2-s-2*p) == 0 and (s/2+p).subs(
          {x: 0, y: 0, u: 1, v: 0}) > 0)


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    old = prior.verify()
    saved = read(next(p for p in spec["source_sha256"] if p.endswith("-fixed-limit.json")))
    saved.pop("partial_lean")
    assert old == saved and spec["inputs"]["family"] == prior.CONTRACT
    checks = {}

    def check(key, value):
        assert value and key not in checks, key
        checks[key] = True

    moment_test(spec, check)
    identities(check)
    return dict(id="R-619", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R618=len(old["checks"]), probes=spec["inputs"],
                scope="Exact mode, moment and real algebra checks only. No numerical radius or lag.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/RoughGap.lean"
        full = harness.run(args.lean_cache.resolve(), Path.home()/".elan")
        result["partial_lean"] = {k: full[k] for k in ("compiler_version", "toolchain",
                                  "source_sha256", "package_revisions", "declarations", "exit_code")}
    if args.write_run:
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(result, indent=2)+"\n")
    else:
        known = read(RUN)
        if not args.lean_cache:
            known.pop("partial_lean")
        if result != known:
            raise ValueError("Run drift")
    print("ROUGH-GAP: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

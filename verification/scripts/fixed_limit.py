"""Fixed-input box comparison: exact identities, not a PDE solver."""
import argparse
import json
from pathlib import Path

import sympy as S
import fixed_wave as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-28"
__version_issued__ = "2026-12-28"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-019-contract-v1.json"
PIN = "b4619b7ef93dd68cc15ae169dbbe54fc3de685aaf86400a3604ae96c803f5fe5"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-28-fixed-limit.json"
read, digest = prior.read, prior.digest


def identities(check):
    # A generic Hessian mixes retained and discarded directions.
    A = S.zeros(4)
    for i in range(4):
        for j in range(i, 4):
            A[i, j] = A[j, i] = S.Symbol(f"a{i}{j}")
    J = S.diag(*([S.Matrix([[0, 1], [-1, 0]])]*2))
    P = S.diag(1, 1, 0, 0)
    d = S.Matrix([S.Symbol("d"), S.Symbol("z"), 0, 0])
    s = S.Matrix([S.Symbol("r"), S.Symbol("w"), 0, 0])
    g = A*d
    rhs = J*P*g-s
    check("skew_projector", P*J == J*P and (J*P).T == -J*P and A*P != P*A)
    check("signed_forcing", S.expand(g.dot(rhs)+d.dot(A*s)) == 0)
    check("shift_test", S.expand(d.dot(rhs+s)-(-J*d).dot(g)) == 0)
    check("split_mask_breaks_skew", S.expand(g.dot(J*S.diag(1, 0, 0, 0)*g)) != 0)

    # Independent polynomial test including differentiated coefficient,
    # exchange and quartic. Variables represent a real slice (u, du, b).
    u, p, b, e, t = S.symbols("u p b e t")
    y = S.Matrix([u, p, b])
    h = S.Matrix(S.symbols("h:3"))
    k = S.Matrix(S.symbols("k:3"))
    W = (1+u**2)*p**2/2+b**4/4-e*b*u**2
    F = S.Matrix([W.diff(z) for z in y])
    H = F.jacobian(y)
    at = lambda f, a: f.subs(dict(zip(y, y+a*h)))
    diff = at(F, 1)-F
    avg = at(H, t).integrate((t, 0, 1))
    check("exchange_variation", F[0].diff(b) == F[2].diff(u) == -2*e*u)
    check("segment_identity", (avg*h-diff).expand() == S.zeros(3, 1))
    check("endpoint_fails", (H*h-diff).expand() != S.zeros(3, 1))
    check("third_variation", S.expand((at(H, t)*h).dot(k).diff(t).subs(t, 0)
          - (h[0]**2*2*p*k[1]+4*u*h[0]*h[1]*k[1]
             +4*p*h[0]*h[1]*k[0]+2*u*h[1]**2*k[0]
             +6*b*h[2]**2*k[2]-2*e*(h[0]**2*k[2]+2*h[0]*h[2]*k[0]))) == 0)
    rel = at(W, 1)-W-F.dot(h)
    # Vary both endpoints by k (h fixed) for the transport part.
    check("asymmetric_remainder", S.expand(sum(rel.diff(z)*w for z, w in zip(y, k))
          - k.dot(diff-H*h)) == 0)


def masks(spec, check):
    for K, L in spec["inputs"]["mask_cases"]:
        assert L >= K > 0
        for scale in (1, 2):
            n = scale*K
            tag = f"K{K}_L{L}_x{scale}_"
            a = {(n, -n, n): 1, (-n, n, -n): 1}
            linear = {k: (1+sum(i*i for i in k)**2)*v for k, v in a.items()}
            check(tag+"linear", prior.box(linear, n) == prior.box(linear, scale*L))
            cube = prior.multiply(a, prior.multiply(a, a))
            diff = set(prior.box(cube, scale*L))-set(prior.box(cube, n))
            check(tag+"tail", diff == ({tuple(3*i for i in k) for k in a} if L >= 3*K else set()))
            for k in diff:
                weight = 1+S.pi**2*sum(i*i for i in k)/64
                check(tag+str(k), bool((S.pi*K/8)**4*weight**2 <= weight**4))


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    old = prior.verify()
    saved = read(next(p for p in spec["source_sha256"] if p.endswith("-fixed-wave.json")))
    saved.pop("partial_lean")
    assert old == saved and spec["inputs"]["family"] == prior.CONTRACT
    checks = {}

    def check(key, value):
        assert value and key not in checks, key
        checks[key] = True

    a = read(next(p for p in spec["source_sha256"] if "production_functional_manifest" in p))
    p = {key: S.Rational(str(val)) for key, val in a["parameters"].items()
         if key in ("Y", "cJJ", "cJK", "cKK", "rho_regularizer", "classii_mass_regularizer", "eta_shell")}
    check("positive_floors", min(p["rho_regularizer"], p["classii_mass_regularizer"]) > 0)
    check("principal", p["Y"] == 1 and p["eta_shell"] == 0)
    check("classii_psd", p["cJJ"] > 0 and p["cJJ"]*p["cKK"] >= p["cJK"]**2)
    identities(check)
    masks(spec, check)
    return dict(id="R-618", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R617=len(old["checks"]), cases=spec["inputs"]["mask_cases"],
                scope="Exact identities, parameters and mask samples. No flow, time or rate certification.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/FixedLimit.lean"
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
    print("FIXED-LIMIT: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

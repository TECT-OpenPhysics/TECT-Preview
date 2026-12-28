"""Exact fixed-wave checks; the uniform energy arguments are analytic."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import sympy as S
import four_wave as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-28"
__version_issued__ = "2026-12-28"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-018-contract-v1.json"
PIN = "bcc5000711af13c3715d2c3de98ca33ff38520a20ea8740ba22bda5b57b90f46"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-28-fixed-wave.json"
read, digest = prior.read, prior.digest


def multiply(left, right):
    out = defaultdict(int)
    for k, x in left.items():
        for h, y in right.items():
            out[tuple(a+b for a, b in zip(k, h))] += x*y
    return dict(out)


def box(x, K):
    return {i: z for i, z in x.items() if max(map(abs, i)) <= K}


def dc(x):
    return S.expand(x.get((0, 0, 0), S.Integer(0)))


def pair_test(M, N, check):
    # U0=sqrt(p) v F. Real unit v factors out, h0=p F^2.
    # Use unnormalized real B with conjugate phase symbols on negative modes.
    a, z, w = S.symbols("a z w", nonzero=True)
    u = {(i, 0, 0): S.Rational(1 if i else 2, 4)/S.sqrt(S.Rational(3, 8))
         for i in (-2, 0, 2)}
    h = multiply(u, u)
    b = {(0, j*d*N, k*d*N): c*phase**d/2 for d in (-1, 1)
         for j, k, c, phase in [(1, 0, 1, S.Integer(1)), (0, 1, 1, S.Integer(1)),
                                (1, 1, 1, z), (1, -1, a, w)]}
    bb = multiply(b, b)
    cube = multiply(b, bb)
    flip = {k: v.subs({z: -z, w: -w}) for k, v in b.items()}
    tag = f"M{M}_N{N}_"
    check(tag+"low_W", not box(multiply(b, h), M) and not box(multiply(flip, h), M))
    check(tag+"low_sigma", box(bb, M) == box(multiply(flip, flip), M)
          and len(box(bb, M)) == 1)
    check(tag+"edge_leak", box(multiply(b, h), N) != box(multiply(flip, h), N))
    check(tag+"not_global_minus", any(flip[k] == v for k, v in b.items()))
    check(tag+"unit", dc(h) == 1 and dc(bb) == (3+a**2)/2)
    # Count closed triangles independently by integrating elementary cosines.
    expected = S.Rational(3, 4)*(z+1/z+a*(w+1/w))
    check(tag+"dc", S.expand(dc(cube)-expected) == 0)
    check(tag+"paired", S.expand(dc(cube)+dc(multiply(flip, multiply(flip, flip)))) == 0)
    check(tag+"energy", S.expand(dc(multiply(bb, bb)) -
          dc(multiply(multiply(flip, flip), multiply(flip, flip)))) == 0)
    drive = multiply(b, u)
    k0 = max(2, (N+1)//2)
    for K in sorted({k0, max(N, k0), 2*N+2}):
        key = tag+f"K{K}_"
        check(key+"same_seed", box(u, K) == u and box(b, 2*K) == b)
        check(key+"h_test", box(h, 2*K) == h)
        check(key+"transverse", box(drive, K) == (drive if N <= K else {}))
        check(key+"initial_slope", S.expand(dc(multiply(box(cube, 2*K), h))-expected) == 0)
        check(key+"linear_zero", dc(multiply(box(b, 2*K), h)) == 0)
    if k0 < N:
        check(tag+"edge_opens", not box(drive, k0) and box(drive, N) == drive)
        check(tag+"cubic_not_in_box", box(cube, 2*k0) != cube)


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    old = prior.verify()
    saved = read(next(p for p in spec["source_sha256"] if p.endswith("-four-wave.json")))
    saved.pop("partial_lean")
    assert old == saved and spec["inputs"]["family"] == prior.CONTRACT
    checks = {}

    def check(key, value):
        assert value and key not in checks, key
        checks[key] = True

    for M, N in spec["inputs"]["mask_cases"]:
        assert 0 <= M < N
        pair_test(M, N, check)
    # Independent real/imaginary and relative-energy identities.
    u, v, x, y, f, B, e = S.symbols("u v x y f B e", real=True)
    d, b0 = x+S.I*y, u+S.I*v
    b = d+b0
    nonlin = lambda z: z**2*S.conjugate(z)
    check("skew_cubic", S.im(S.expand(S.conjugate(d)*nonlin(b)
          + S.conjugate(b0)*(nonlin(b)-nonlin(b0)))) == 0)
    check("new_drive", S.re(-S.I*B*(-2*e*f)) == 0)
    check("wrong_quadrature", S.expand(S.im(-S.I*B*(-2*e*f))) == 2*e*B*f)
    check("source_sign", S.expand(-S.I*(-2*e*S.I*B*f)) == -2*e*B*f)
    check("shifted_quartic", S.expand(x**2/4+x*y+u*x/2+y**2
          -(x**2/8-u*x/2)-(x+4*y)**2/8-u*x+y**2) == 0)
    t, C, ell, s, tau = S.symbols("t C ell s tau", positive=True)
    check("uniform_gap", S.expand(2*s*t-2*C*t**2-ell*tau/2 -
          (2*(s-ell)*t + (ell-2*C*t)*t + ell*(t-tau/2))) == 0)
    check("slope_oracle", 0 < S.Rational(old["slope_bounds"][0]) < S.Rational(old["slope_bounds"][1]))
    check("positive_event", S.Rational(old["probability_lower"]) > 0)
    return dict(id="R-617", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R614=len(old["checks"]), event_floor=old["probability_lower"],
                slope_floor=old["slope_bounds"][0], cases=spec["inputs"]["mask_cases"],
                scope="Exact moments, finite masks and identities. No numerical lag or flow verification.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/FixedWave.lean"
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
    print("FIXED-WAVE: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

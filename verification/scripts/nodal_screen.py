"""Exact fixtures for the R-625 nodal obstruction, not a PDE solver."""
import argparse
from fractions import Fraction as Q
from math import comb
import json
from pathlib import Path

import sympy as S

import phase_triads as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-29"
__version_issued__ = "2026-12-29"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-027-contract-v1.json"
PIN = "979abe1454dc1966427382f8ece7590408f07696ad890e2988371ba522cc4ac9"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-29-nodal-screen.json"
read, digest = prior.read, prior.digest


def sign_mode(n):
    # pi times the complex Fourier coefficient of sign(cos).
    if not n % 2:
        return Q(0)
    return Q(2 * (1 if n % 4 == 1 else -1), n)


def mode(n):
    return (2 * sign_mode(n) + sign_mode(n-2) + sign_mode(n+2)) / 4


def gram(box, check):
    # f^2/A^2 = cos^4, recovered from its Laurent coefficients.
    def moment(k):
        return S.Rational(comb(4, 2+k//2), 2**4) if abs(k) <= 4 and k % 2 == 0 else 0

    indices = list(range(0, box+1, 2))
    # Jacobian / F^2 is TWICE the cos^4 Gram (derivative of h^2).
    mat = S.Matrix([[moment(i-j)+moment(i+j) for i in indices] for j in indices])
    check(f"gram_{box}", mat.is_positive_definite is True)
    killed = mat.copy()
    killed[0, :] = S.zeros(1, len(indices))
    check(f"rank_control_{box}", killed.det() == 0)
    return str(mat.det())


def sideband(lag, band, check):
    # Exact axial Fourier sums: fixed h=1, d=cos(lag theta).
    # Store amplitudes before the two 1/sqrt(L) carrier factors.
    def low(L):
        h = {0: Q(1)}
        for s in (-1, 1):
            h[s*L] = Q(1)
            for j in (-lag, lag):
                h[s*L+j] = Q(s, 2)
        mass, flux = {}, {}
        for i, x in h.items():
            for j, y in h.items():
                k = i-j
                if abs(k) > band:
                    continue
                # Crosses with the constant term scale as 1/sqrt(L).
                root = int(S.sqrt(L))
                assert root**2 == L
                a = x*y / (root**(int(i != 0)+int(j != 0)))
                mass[k] = mass.get(k, 0) + a
                flux[k] = flux.get(k, 0) + Q(i+j, 2)*a
        return mass, flux

    L = (band+lag+1)**2
    mass, flux = low(L)
    for i in range(-band, band+1):
        want = int(i == 0) + (3*int(i == 0)+Q(int(abs(i) == 2*lag), 2))/L
        check(f"mass_{lag}_{i}", mass.get(i, 0) == want)
        check(f"current_{lag}_{i}", flux.get(i, 0) == 2*int(abs(i) == lag))
    check(f"carrier_alias_{lag}", low((int(S.sqrt(lag))+1)**2)[1] != flux
          or low((int(S.sqrt(lag))+1)**2)[0].get(1) != mass.get(1))


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    checks = {}

    def check(key, truth):
        if not truth or key in checks:
            raise ValueError(key)
        checks[key] = True

    old = read(prior.RUN)
    old.pop("partial_lean")
    check("replay_R624", prior.verify() == old)
    ref = read(prior.CONTRACT)
    check("pair", all(spec[k] == ref[k] for k in ("inputs", "scope", "observable", "domain")))
    t = spec["tests"]
    shift = spec["inputs"]["mode"][0]
    check("observed_shift", shift == t["shift"] and shift % 4 == 2)
    n, z, k, h = S.symbols("n z k h")
    w = lambda j: (k*j)**4 + z*(k*j)**2
    gap = S.Poly(w(n+shift)-w(n), n)
    check("cubic_gap", gap.degree() == 3 and gap.LC() == 4*shift*k**4)
    check("negative_tail_shift", (w(n+shift)-w(n)).subs(n, -n-shift).expand()
          == (w(n)-w(n+shift)).expand())
    c = 1/n - 1/(2*(n-2)) - 1/(2*(n+2))
    check("cosine_square_convolution", S.cancel(c + 4/(n*(n*n-4))) == 0)
    for width in t["tail_orders"]:
        ns = list(range(width+1, 2*width, 2))
        check(f"tails_{width}", bool(ns) and all(
            mode(m) == mode(-m) == Q(-4*(1 if m % 4 == 1 else -1), m*(m*m-4))
            for m in ns))
        check(f"lost_sign_{width}", all(mode(m)*mode(m+shift) < 0 for m in ns))
        check(f"wrong_band_{width}", all(mode(m)*mode(m+t["comparison_shift"]) > 0
                                         for m in ns))
        check(f"even_{width}", all(not mode(m+1) for m in ns))
    check("low_exceptions", any(mode(j)*mode(j+shift) > 0 for j in range(-shift, 2)))
    r = Q(t["regularity"])
    decay = int(S.degree(S.denom(S.cancel(c)), n))
    signal = Q(2*decay-1, gap.degree())
    error = 1 + r/gap.degree()
    check("regularity", 2 < r < decay-Q(1, 2))
    check("strict_order", signal < error < 2)
    check("critical_control", 1 + Q(2, gap.degree()) == signal)
    check("unbounded_column", S.degree(w(n), n)-decay == 1)
    check("opposite_sign", S.expand((1+h)**2-(1-h)**2) == 4*h)
    check("carrier_density", S.expand((1+h)**2+(1-h)**2) == 2+2*h**2)
    for j in t["path_lags"]:
        sideband(j, spec["inputs"]["M"], check)
    grams = {str(m): gram(m, check) for m in t["gram_cutoffs"]}
    return dict(id="R-625", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R624=len(old["checks"]), normalized_moment_jacobian_determinants=grams,
                signed_signal_order=str(signal), integrated_error_order=str(error),
                scope="Exact algebraic controls; not a numerical flow or a proof of the analytic estimates.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/NodalScreen.lean"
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
    print("NODAL-SCREEN: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

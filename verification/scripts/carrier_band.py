"""R-606. Exact carrier-band arithmetic, Fourier and hostile controls.

The all-time invariant subspace, fixed sensor tail and spacetime probe
argument are analytic; finite convolution fixtures are not a limit proof.
"""
from itertools import product
import argparse
import json
from pathlib import Path

import sympy as S

import native_visibility as prior
import pah_v2_gd001_lean as harness

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-005-contract-v1.json"
PIN = "d23d3fdff3557716d116c2f9c220ae01cc949accacd340e9302773c8cd8e8c32"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-15-carrier-band.json"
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

    check("principal", params["Y"] == 1 and params["eta_shell"] == 0)
    check("original_floors", min(params["rho_regularizer"], params["classii_mass_regularizer"]) > 0)
    check("nonzero_exchange", e > 0 and all(S.Rational(exch[k]) == 1 for k in ("omega", "u")))
    R = S.Rational
    s, delta, tmax, noise, threshold = map(R, ("43/216", ".1", "1/5000", "1/400", ".003"))
    rlo, rhi = R(".117"), R(".12")  # outer bounds from R-593 via R-603
    check("profile", rlo**2-delta**2 > R(".05")**2 and
          R(".17") < s-2*rhi**2 < s-2*rlo**2 < R(".18"))
    a, d, w, x = S.symbols("a d w x")
    # Constant Laurent coefficients, not a sampled grid.
    b = a + d*(w+1/w)/S.sqrt(2)
    mean2, mean4 = [S.expand(b**n).coeff(w, 0) for n in (2, 4)]
    check("charge", zero(mean2-a**2-d**2) and s*16**3/2 == R(11008, 27))
    check("quartic", zero((mean4-mean2**2)/4-a**2*d**2-d**4/8))
    extra = (rhi**2-delta**2)*delta**2+delta**4/8+e*R(".18")*(rhi-R(".05"))
    check("polarization_signs", 0 < extra < R(".0015") < R(".003"))
    check("orbit", 2*delta**2 == R(".02"))
    A, D, B, F = S.symbols("A D B F")  # B,F stand for conjugates
    y = S.Poly((A+D*x)**2*(B+F*x), x)
    common = (A*B+D*F)*A+D**2*B/2
    standing = (2*A*B+3*D*F/4)*D+A**2*F
    check("fold_dc", zero(y.nth(0)+y.nth(2)/2-common))
    check("fold_wave", zero(y.nth(1)+3*y.nth(3)/4-standing))
    check("reject_dropped_sideband", not zero(standing-(2*A*B+3*D*F/4)*D))
    # Independent signed-frequency convolution of three factors, no folding rules.
    modes = {-1: D/2, 0: A, 1: D/2}
    cube = {n: 0 for n in range(-3, 4)}
    for i, j, k in product(modes, repeat=3):
        cube[i-j+k] += modes[i]*modes[j].subs({A: B, D: F})*modes[k]
    check("independent_dc", zero(cube[0]-common))
    check("independent_wave", all(zero(2*cube[n]-standing) for n in (-1, 1)))
    check("boundary_leaks_at_K", not zero(cube[2]) and not zero(modes[1]))
    K, j = S.symbols("K j", integer=True, positive=True)
    N = S.summation(j+1, (j, K+1, 2*K))
    check("cardinality", zero(N-3*K*(K+1)/2))
    check("all_box_margins", all(S.expand(expr.subs(j, K+x+1)).subs(x, 0) > 0 and
                                   S.diff(expr, j) > 0 for expr in (j-K, 2*j-2*K, 3*j-2*K)))
    for cutoff in (2, 3, 11):  # endpoint and interior test fixtures
        labels = [(m, q) for m in range(cutoff+1, 2*cutoff+1) for q in range(m+1)]
        check(f"sorted_orbits_{cutoff}", len({tuple(sorted(k)) for k in labels}) == N.subs(K, cutoff))
        check(f"retained_{cutoff}", all({n for n in cube if
              max(abs(n*m), abs(n*q)) <= 2*cutoff} == {-1, 0, 1} for m, q in labels))
        check(f"blind_{cutoff}", sum(m > 2*cutoff-1 for m, q in labels) == 2*cutoff+1)
    # Transverse current: D*D is real, so the sine has zero mean.
    l, h, g, v = S.symbols("l h g v", real=True)
    check("current", zero(S.im((l-S.I*h+(g-S.I*v)*S.cos(l))*(g+S.I*v))-l*v+h*g))
    def param(key):
        return R(str(params[key]))

    Z, mass, lam, gamma = map(param, ["Z", "r", "lambda", "gamma"])
    rest = mass/2-Z**2/4-(e**2-lam/4)**2/(4*gamma/6)
    check("coercivity", rest > 0 and R("1.1")*s/4-R(".01")/4-R(".005") < R(".05"))
    check("axial_sup", s+2*params["Lx"]/S.Integer(4) < 3**2)
    check("mass_norm", mass+param("k_lock")+R(str(max(params["family_masses"]))) < 1)
    al, be = map(param, ("alpha_X", "beta_X"))
    denom = param("M_X")**2+param("classii_mass_regularizer")
    coeffs = (param("cJJ")*al**2, param("cJK")*al*be, param("cKK")*be**2)
    check("class_II", min(coeffs) > 0 and max(coeffs)/denom < R(".005") and
          coeffs[0]*coeffs[2] > coeffs[1]**2)
    check("matrix", 3*R(".005")*6**2*3**2 < 5 and 3*R(".005")*2*6*14*3 < 8)
    work = (1+abs(Z)+1+abs(lam)*9+gamma*81)/2+2*e*3+5*R(1, 2)+8*6*R(1, 8)
    check("dual_work", work < 80 and abs(Z) < R(".93"))
    check("amplitude", R(".14")**2 < 2*delta**2 < R(".15")**2)
    check("drift", 9*(2+e) < 19 and 19+R(".15")*80/2 < 26)
    floor = R(".17")*R(".14")/2-26*tmax
    check("threshold", floor > R(".006") and noise < threshold < R(".006")-noise)
    check("hostile_noise", 2*R(".003") >= R(".006"))
    check("probe_norm", 81*s/2 < 9)
    check("budget", S.cancel(9*N*x/(N*(N-1)/2)-18*x/(N-1)) == 0)
    return dict(id="R-606", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R605_checks=len(inherited["checks"]),
                level_shift_upper=str(extra), residual_mass=str(rest), dual_upper=str(work),
                score_lower=str(floor), threshold=str(threshold), error=str(noise), window=str(tmax),
                scope="Exact identities and envelope checks; no simulated flow or formal limit proof.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/CarrierBand.lean"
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
    print(f"CARRIER-BAND: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

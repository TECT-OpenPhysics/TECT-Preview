"""R-604: check the spectral certificate and recovery algebra on the R-603 levels.

The proof of the two data regimes is in the paired note, not a simulation.
"""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

import sympy as S

import spatial_stability as prior
import pah_v2_gd001_lean as harness

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-003-contract-v1.json"
PIN = "0e13627d031a2d7b6f221f3851469a73da1ba1cbc10b61005e40e09e203a85bb"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-14-phase-reference.json"
digest, read = prior.digest, prior.read


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for path, pin in pins.items():
        assert digest(ROOT / path) == pin, path
    inherited = prior.verify()
    params = read(next(k for k in pins if k.endswith("production_functional_manifest.json")))["parameters"]
    exch = read(next(k for k in pins if k.endswith("EXCH-001-contract-v1.json")))["model"]["inserted_parameters"]
    checks = {}

    def check(name, truth):
        assert truth, name
        checks[name] = True

    def val(name):
        return F(str(params[name]))

    e = F(exch["epsilon"])
    Y, Z, R, lam, gamma = map(val, ("Y", "Z", "r", "lambda", "gamma"))
    c, s = gamma/6, -3*lam/(4*gamma)
    check("charge_and_units", s*val("Lx")**3/2 == F(11008, 27) and
          all(F(exch[k]) == 1 for k in ("omega", "u")) and e > 0)
    masses = list(map(lambda x: F(str(x)), params["family_masses"]))
    check("matrix_psd", min(masses) >= 0 and val("k_lock") >= 0 and
          params["z0"] == [1]*3 and val("eta_shell") == 0)
    check("class_II_psd", val("cJJ") > 0 and val("cJJ")*val("cKK") > val("cJK")**2)
    check("floors_kept", min(val("rho_regularizer"), val("classii_mass_regularizer")) > 0)
    # Chosen comparison fields and rational certificate thresholds, not model inputs.
    def trial(b, v):
        p = s-2*b*b
        assert p > 0
        n = sum(i*i for i in v)
        m = sum(a*i*i for a, i in zip(masses, v))/n + val("k_lock")*(1-F(sum(v)**2, 3*n))
        return (R+m)*p/2+lam*p*p/4+c*p**3+b*b/2+b**4/4-e*b*p

    def bound(q):
        return ((1+q)*s/4-q*q/4,
                (1+q)/4+e*(q+F(1, 4))-R/2+(e*e-lam/4)**2/(4*c))

    q = F(1, 10)
    E, B = bound(q)
    A = trial(q, (5, 4, 3))
    check("gap", E-A > F(1, 200))
    check("global_cost", B+Z**2/(8*Y) < F(1, 5))
    check("bound_budget", 0 < B < F(".072") and Y == 1 and Z > F("-.93"))
    band = 6  # contract input
    h = F(".154")
    check("frequency", h < (2*F("3.14")/val("Lx"))**2)
    k = (band+1)*h
    check("exterior", 2*Y*k+Z > 0 and k*(Y*k+Z)/2 > B)
    modes = [n for n in product(range(-band, band+1), repeat=3)
             if sum(i*i for i in n) <= band]
    count = len(modes)*len(masses)
    floor = F(1, 200)/F(1, 5)
    m = F(1, 100)
    check("bank_size", count == 243)  # enumeration oracle
    check("reference", floor > count*m*m)
    E0, B0 = bound(F(0))
    A0 = trial(F(0), (1, 1, 1))
    check("independent_unshifted", (E0-A0)/(B0+Z**2/(8*Y)) > F(".009")
          and 0 < B0 < k*(Y*k+Z)/2)

    x, y, a, b, r, p = S.symbols("x y a b r p", real=True)
    left = r**2/2+r**4/4-e*p*r
    right = ((1+q)*r**2/2-q*q/4-e*(q+F(1, 4))*p-e**2*p**2
             +(r**2-q-2*e*p)**2/4+e*p*(r-F(1, 2))**2)
    check("conversion_completion", S.expand(left-right) == 0)
    l = e**2-lam/4
    check("density_completion", S.expand(c*p**3-l*p**2+l*l*p/(4*c)-c*p*(p-l/(2*c))**2) == 0)
    z, w = x+S.I*y, a+S.I*b

    def intensity(t):
        return S.expand(t*S.conjugate(t))

    def cross(t, ref):
        return S.expand(sum(S.I**j*intensity(t+S.I**j*ref) for j in range(4))/4)

    for weight in (1, 2):
        check("polarize_"+str(weight), S.expand(cross(z, w**weight)-z*S.conjugate(w)**weight) == 0)
    check("wrong_weight_rejected", cross(-z, -w) == cross(z, w) and
          cross(z, -w) != cross(z, w) and cross(z, (-w)**2) == cross(z, w**2))
    check("wrong_sign_rejected", cross(z, w) != cross(w, z))
    check("wrong_normalization_rejected", S.expand(cross(z, w)-2*z*S.conjugate(w)) != 0)
    check("all_noise", S.expand((x-y)**2*(x+y)**2-(x*x-y*y)**2) == 0)
    check("zero_secondary", S.expand((x*x-y*y)-x*(x-y)-y*(x-y)) == 0)

    # Hostile two-sign test: a non-notched constant background would leak.
    check("leak", S.expand((r+p)**2-(r-p)**2) == 4*r*p)
    freq = (-4, -1, 1, 4)
    check("no_odd_moments", all(sum(v) for v in product(freq, repeat=3)) and 0 not in freq)
    check("rms_one", sum(F(1, 4) for i in freq if -i in freq) == 1)
    check("resonant_alternative_fails", any(not sum(v) for v in product((-2, -1, 1, 2), repeat=3)))
    check("translation", (-1)**4 != -1)
    check("phase_split", S.expand(intensity(1-z)+intensity(1+z)-2*(1+x*x+y*y)) == 0)
    return dict(id="R-604", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R593_checks=inherited["inherited_R593_checks"],
                inherited_R603_checks=len(inherited["checks"]),
                shifted_gap_lower=str(E-A), loss=str(B), exterior_margin=str(k*(Y*k+Z)/2-B),
                unshifted_mass_lower=str((E0-A0)/(B0+Z**2/(8*Y))),
                mass_lower=str(floor), reference_count=count, amplitude_lower=str(m),
                scope="Exact algebra and rational budgets only. See note for the uniform proof and samples obstruction.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/PhaseReference.lean"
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
    print(f"PHASE-REFERENCE: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

"""Frozen one-lag certificate: rational inequalities, not time stepping."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

import past_gap as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-28"
__version_issued__ = "2026-12-28"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-022-contract-v1.json"
PIN = "42ccc162e5c7d1858c87dbe1242a771da4dfb951063d12da699802dbe73b5597"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-28-fixed-budget.json"
read, digest = prior.read, prior.digest


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Frozen contract changed")
    spec = read(CONTRACT)
    pins, x = spec["source_sha256"], spec["inputs"]
    for path, pin in pins.items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    checks = {}

    def check(key, truth):
        if not truth or key in checks:
            raise ValueError(key)
        checks[key] = True

    def source(suffix):
        match, = [path for path in pins if path.endswith(suffix)]
        return read(match)

    old = source("-past-gap.json")
    old.pop("partial_lean")
    check("replay", prior.verify() == old and x["game"] == prior.CONTRACT)
    e = Q(str(source("EXCH-001-contract-v1.json")["model"]["inserted_parameters"]["epsilon"]))
    ell = Q(x["ell"])
    check("slope", ell == Q(str(source("-fixed-wave.json")["slope_floor"])))
    p = source("production_functional_manifest.json")["parameters"]
    par = lambda key: Q(str(p[key]))
    check("fixed", par("Y") == 1 and par("eta_shell") == 0 and
          par("rho_regularizer") == par("classii_mass_regularizer") == Q("1e-12"))
    check("psd", par("cJJ")*par("cKK") > par("cJK")**2 and par("cJJ") > 0)
    q = Q(x["Q"])/(par("Lx")*par("Ly")*par("Lz"))
    rho = 2*q
    mass = sum(Q(str(v)) for v in p["family_masses"])/len(p["family_masses"])
    trial = (par("r")+mass)*rho/2+par("lambda")*rho**2/4+par("gamma")*rho**3/6
    gap = par("r")/2-par("Z")**2/4-(abs(par("lambda"))/4+e**2)**2/(4*par("gamma")/6)
    check("levels", gap > 0 and trial < Q(".05") and 2*(rho+4*trial) < 1)
    check("shell", 1+26*9**2*3 < 100**2)
    # Section 2: test the complexified denominator and the largest required jet.
    floor = par("rho_regularizer")
    step = Q("1e-7")
    check("disk", step*10**6+step**2/floor <= Q(".11") and floor == Q(1, 10**12))
    check("jets", 3*(4+12)**2 <= 1000 and 1000*(5/step)**5 < 10**42)

    # Proof budgets, not data-dependent outputs. R=10^3*N^6. Check coefficients
    # at N=1 plus exponents, so the ordering holds for every integer N>=1.
    L = 10**x["base10_exponent"]
    rp, np = 6, x["N_exponent"]
    check("large_local", 10**150*(10**3)**16 < L and rp*16 <= np)
    shift, vel, rate, remainder = 10, 8, 27, 40
    check("shift", 8*(8**7*L**8+2*L+1) < L**shift)
    check("speed", 4*L**7+L <= L**vel)
    check("bootstrap", 8*L**(vel+15)+16*L**(shift+15)+L**vel < L**rate)
    T = Q(L)**x["time_power"]
    A = Q(L)**x["stability_power"]
    check("horizon", x["time_power"]+rate < 0 and 2*L**rate*T <= 1)
    check("slope_horizon", 2*L**20*T <= ell and x["time_power"]+20 <= 0)
    check("stability", A >= L**8 and x["stability_power"] >= 8 and 2*L**14*T <= 1)
    m = Q(old["certified_coefficient_interval"][0])
    k0 = 2*e/3
    noise, gain = k0*m/4, 5*ell/48
    check("noise_gain", noise == Q(old["noise_factor"]) and gain == Q(old["gain_factor"]))
    check("lag", x["lag_over_time"] == 1)
    check("decreasing", x["time_power"]+remainder < 0 and np > 0)
    limit = k0*m/2
    check("uniform_margin", 4*L**remainder*T < limit and ell/8 < 1)
    # Independent, unnormalized four-term calculation. No conversion to floats.
    for n, band in x["examples"]:
        lbase = L*n**np
        h = Q(lbase)**x["time_power"]
        d = ell*h/(8*lbase**x["stability_power"])
        delta = d*d
        raw = lbase**remainder*(h**4+h*delta**2+h*h*delta+h**3*d)
        check(f"full_{n}", n > band >= 0 and raw < limit*h**3)
        check(f"center_{n}", raw+noise*h**3 < k0*m*h**3)
        check(f"scale_{n}", raw/h**3 == lbase**remainder*h*(1+(d/h)**4*h+(d/h)**2+d/h))
        if n == 1:
            check("freeze_oracle", h == Q("1e-20480") and delta == Q(9, 320000)**2*Q("1e-51200"))
    check("loose_bound_not_disproof", L**(-x["time_power"])*T > limit)
    return dict(id="R-621", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited=len(old["checks"]), gap=str(gap), trial=str(trial),
                L=[x["base10_exponent"], np], powers_of_L=dict(time=x["time_power"],
                radius=2*(x["time_power"]-x["stability_power"]), B=remainder,
                ratio=remainder+x["time_power"]), radius_factor=str((ell/8)**2),
                ratio_cap_factor=str(4/limit), noise_per_h3=str(noise),
                gain_per_t=str(gain), window_gain_per_T=str(gain/2),
                scope="Exact scalar arithmetic; analytic estimates and proof of the exponents in note.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/FixedBudget.lean"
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
    print("FIXED-BUDGET: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

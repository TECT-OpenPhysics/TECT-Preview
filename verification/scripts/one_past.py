"""R-615: deterministic single-read forecast and exact minimax margins.

This verifier replays the inherited bounds and checks the scalar argument.
The source note proves the conditional and observable-input statements.
"""
import argparse
import json
from pathlib import Path

import sympy as S

import four_wave as parent
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-27"
__version_issued__ = "2026-12-27"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-016-contract-v1.json"
PIN = "53c176429df0f7c0bac81b1d93f18dd71fe83fbeec35767844c35166b78ccbe9"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-27-one-past.json"
digest, read = parent.digest, parent.read


def forecast(y, t, T, drift=0):
    """A scalar from the past, two public lags and an optional present correction."""
    return drift*t**2 + (t/T)*(drift*T**2-y)


def selected(y, t, T, drift, lower, upper):
    """Only on the observable high-quartic event."""
    return drift*t**2 + t*(lower+upper)*S.sign(drift*T**2-y)/2


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    spec = read(CONTRACT)
    pins = spec["source_sha256"]
    for path, expected in pins.items():
        assert digest(ROOT / path) == expected, path
    checks = {}

    def check(name, value):
        assert value, name
        checks[name] = True

    issued = read(next(k for k in pins if k.endswith("four-wave.json")))
    issued.pop("partial_lean")
    report = parent.verify()
    check("R614_exact_replay", report == issued and all(report["checks"].values()))
    base = read(parent.CONTRACT)
    check("unchanged", all(spec[k] == base[k] for k in ("family", "inputs", "condition", "scope")))
    R = S.Rational
    a, T, delta = [R(spec["inputs"][k]) for k in ("left", "right", "absolute_endpoint_error")]
    l, u = map(R, report["slope_bounds"])
    b = R(report["remainder"])
    check("domain", 0 < a < T and 0 < l < u and b > 0 and delta > 0)
    check("mass", R(report["probability_lower"]) > R("1e-6"))
    # Real-valued symbols; signs of noise and remainders are unconstrained.
    t, s, C, rp, rm, nu = S.symbols("t s C rp rm nu", real=True)
    y = -s*T+C*T**2+rm+nu
    goal = s*t+C*t**2+rp
    residual = rp+(t/T)*(rm+nu)
    check("one_read_identity", S.expand(goal-forecast(y, t, T, C)-residual) == 0)
    check("raw_identity", S.expand(goal-forecast(y, t, T)-residual-C*t*(t+T)) == 0)
    check("missing_sign_hostile", S.expand(goal+forecast(y, t, T, C)).coeff(s) == 2*t)
    check("wrong_clock_hostile", S.expand(goal-forecast(y, t, t, C)).coeff(s) == t-T)
    check("paired", S.expand(goal-forecast(y, T, T, C)-residual).subs(t, T).expand() == 0)
    # R-614 section 4 L2 estimates, derivative at finite cutoff.
    eps = R(read(next(k for k in pins if k.endswith("EXCH-001-contract-v1.json")))
            ["model"]["inserted_parameters"]["epsilon"])
    drift_cap = eps*R(".31")*18/2
    lower = l*t-b*t**2
    upper = b*t**2+t*(b*T+delta/T)
    raw = upper+drift_cap*t*(t+T)
    narrow = (u-l)*t/2+b*t**2
    gain = lower-upper
    check("increasing_lower", lower.diff(t).subs(t, T) > 0)
    check("increasing_gain", gain.diff(t).subs(t, T) > 0)
    check("positive_coefficients", all(k >= 0 for f in (upper, raw, narrow)
                                      for k in S.Poly(f, t).all_coeffs()))
    lb, ub, direct, sharp = lower.subs(t, a), upper.subs(t, T), raw.subs(t, T), narrow.subs(t, T)
    check("uniform", 0 < sharp < ub < direct < lb)
    check("matched", gain.subs(t, a) > lb-ub > 0)
    check("sign_read", lower.subs(t, T) > delta)
    check("adversarial_scoring", lb + delta > direct + delta > ub + delta > sharp + delta)
    check("same_lag_rule", delta+2*b*T**2 == ub)
    check("even_blind_sign", l*T > (b+drift_cap)*T**2+delta)
    # A positive-mass phase slice can be hidden by admissible past noise.
    limit = (delta-b*T**2)/T
    floor = limit*t-b*t**2
    check("maskable", 0 < limit < l and limit*T+b*T**2 == delta)
    check("masked_gain_limit", floor.diff(t).subs(t, T) > 0 and floor.subs(t, a) > 0)
    check("masked_order", sharp < floor.subs(t, a) <= floor.subs(t, T) < ub)
    # Test an explicit corner set of the remainder envelope. Not solution samples.
    for sign in (-1, 1):
        for velocity in (l, u):
            for noise_sign in (-1, 1):
                for rem_sign in (-1, 1):
                    readout = -sign*velocity*T+C*T**2+rem_sign*b*T**2+noise_sign*delta
                    guess = selected(readout, t, T, C, l, u)
                    assert S.expand(guess-C*t**2-sign*(l+u)*t/2) == 0
    check("selected_corners", True)
    return dict(id="R-615", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R614=len(report["checks"]),
                T=str(T), left=str(a), error=str(delta), drift_cap=str(drift_cap),
                current_lower=str(lb), raw_upper=str(direct), corrected_upper=str(ub),
                same_t_gain=str(gain.subs(t, a)), selected_upper=str(sharp),
                mask_limit=str(limit), masked_floor=str(floor.subs(t, a)),
                masked_end=str(floor.subs(t, T)),
                scored_current_lower=str(lb+delta), scored_corrected_upper=str(ub+delta),
                scope="Exact O plus one past scalar. Worst-case risk, not physical calibration.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/OnePast.lean"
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
    print(f"ONE-PAST: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

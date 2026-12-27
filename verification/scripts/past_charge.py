"""R-616: exact constants and masked moment checks. Not a flow verifier."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

import sympy as S

import one_past as prev
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-27"
__version_issued__ = "2026-12-27"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-017-contract-v1.json"
PIN = "3026eae9f561fbed57ae80ba14bf6bfcf3a307e06b51348df6e074ea2e0bd5e8"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-27-past-charge.json"
digest, read = prev.digest, prev.read
R = S.Rational


def forecast(y, t, drift, baseline, scale):
    """One scalar and present or public inputs."""
    return drift*t**2 + t*(baseline-y)/scale


def moments(check):
    # Tuple enumeration vs masked Laurent products.
    modes = [(i*d, j*d, d*u, d*v, v) for i, j, u, v in
             ((1, 0, 0, 0), (0, 1, 0, 0), (1, 1, 1, 0), (1, -1, 0, 1))
             for d in (-1, 1)]

    def count(n, masked):
        cnt = Counter()
        for terms in product(modes, repeat=n):
            if masked and any(abs(terms[0][k]+terms[1][k]) > 1 for k in (0, 1)):
                continue
            i, j, u, v, k = map(sum, zip(*terms))
            if not i and not j:
                cnt[u, v, k] += 1
        return cnt

    a, x, y, z, w = S.symbols("a x y z w", nonzero=True)
    wave = x+1/x+y+1/y+z*x*y+1/(z*x*y)+a*(w*x/y+y/(w*x))

    def dc(poly):
        return S.expand(poly).coeff(x, 0).coeff(y, 0).expand()

    def expr(cnt):
        return sum(n*z**i*w**j*a**k for (i, j, k), n in cnt.items())

    cube, fifth = count(3, False), count(5, True)
    trunc = sum(x**i*y**j*dc(wave**3*x**(-i)*y**(-j))
                for i, j in product(range(-1, 2), repeat=2))
    check("cubic", expr(cube) == dc(wave**3))
    check("masked_fifth", expr(fifth) == dc(wave**2*trunc))
    check("mask_matters", fifth != count(5, False))
    check("pairs", all(n == cnt[-i, -j, k] and abs(i)+abs(j) == 1
                       and abs(j) == k % 2 for cnt in (cube, fifth)
                       for (i, j, k), n in list(cnt.items())))
    check("powers", {k for _, _, k in cube} == {0, 1} and
          {k for _, _, k in fifth} == set(range(4)))
    return [2*cube[1, 0, 0], 2*cube[0, 1, 1]], [fifth[1-k%2, k%2, k] for k in range(4)]


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    spec = read(CONTRACT)
    pins = spec["source_sha256"]
    for name, sha in pins.items():
        assert digest(ROOT / name) == sha, name
    checks = {}

    def check(name, test):
        assert test, name
        checks[name] = True

    base = read(prev.CONTRACT)
    check("game", all(spec[k] == base[k] for k in ("family", "inputs", "condition", "scope", "loss")))
    report = prev.verify()
    issued = read(prev.RUN)
    issued.pop("partial_lean")
    check("R615_replay", report == issued and all(report["checks"].values()))
    T, t0, lower = map(R, (report["T"], report["left"], report["current_lower"]))
    pars = read(next(x for x in pins if x.endswith("production_functional_manifest.json")))["parameters"]
    e = R(read(next(x for x in pins if x.endswith("EXCH-001-contract-v1.json")))["model"]["inserted_parameters"]["epsilon"])
    val = lambda key: R(str(pars[key]))
    z, lam, gam, mass = map(val, ("Z", "lambda", "gamma", "r"))
    check("units", 0 < t0 < T and val("Y") == 1 and val("Lx") == 16 and e == R(1, 16))
    # R-593 bracket; intervals for the analytic bounds in sections 2-5.
    lo, hi = R(".1175720768512"), R(".1175720768514")
    pl, ph = (R(43, 216)-2*v**2 for v in (hi, lo))
    cap = R(".677")
    check("profile", 0 < pl <= ph < R(".415")**2 and ph*8/3 < cap**2 < R(".46"))
    k0, k1 = (R(x)/4 for x in ("3.14159", "3.14160"))
    check("dispersion", 2*k0**2+z > 0 and R("-.191") < k0**2*(k0**2+z)
          < k1**2*(k1**2+z) < R("-.189"))
    check("shift", R("-.026") < mass-R(1, 2) and mass+R(".22")-R(1, 2) < R(".195")
          and R(".026") + R(".191") < R(".22") and abs(z) < R(".93"))
    den = val("M_X")**2+val("classii_mass_regularizer")
    aa = val("alpha_X")**2*val("cJJ")/den
    bb = val("alpha_X")*val("beta_X")*val("cJK")/den
    cc = val("beta_X")**2*val("cKK")/den
    check("matrix", aa*cc > bb**2 and min(aa, bb, cc) > 0 and
          12*(aa+2*bb+cc) < R(".13") and 6*(4*aa+20*bb+16*cc) < R(".57")
          and 6*(4*aa+96*bb+128*cc) < R("3.1"))
    for n, sup, l2, weight, upper in [
            (3, (R(".32"), R(".24"), R(".30")), (R(".15"), R(".13"), R(".34")), R(".46"), R(".24")),
            (1, (R(".68"), R(".27"), R(".22")), (R(".415"), R(".15"), R(".10")), 1, R(".35"))]:
        def series(j):
            return [cap**n*S.binomial(2*n, n+i)*(k1*abs(i))**j/4**n
                    for i in range(-n, n+1)]
        check(f"test_{n}", all(sum(series(j)) < q for j, q in enumerate(sup))
              and all(sum(t**2 for t in series(j)) < q**2 for j, q in zip((0, 2, 4), l2)))
        if n == 1:
            check("initial_gradient", sum(t**2 for t in series(1)) < R(".19")**2)
        a, b, c = sup
        w = l2[2]+R(".93")*l2[1]+R("1.5")*l2[0]+R(".4")*(R(".31")+R(".27"))*b+R(".063")*c
        w += R("3.1")*a*(R(".31")**2/2+R(".27")**2)+R(".4")*(R(".27")*b+R(".22")*a)+R(".4")*a*R(".03")/2
        check(f"weak_{n}", R(".22")*w+R(".032")*a/8+weight*R(".22")**2 < upper)
    d = R(".22")*T
    check("axial", d**2+32*d*S.sqrt(R(".03")*d) < (R(".69")-cap)**2 and
          R(".03")*d+32*R(".03")*S.sqrt(R(".03")*d) < (R(".31")-R(".27"))**2 and
          S.sqrt(ph)+d < R(".415") and S.sqrt(R(".03")*d)+R(".19") < R(".20"))
    for i, j, v in [(1, 1, R(".164")), (3, 5, R("1.3"))]:
        check(f"radial_{i}", (i*lam)**2/(4*j*gam) < v
              and i*lam*R(".69")**2+j*gam*R(".69")**4 < v)
    check("matrix_at_radius", R(".13")*R(".69")**2 < R(".063") and R(".57")*R(".69") < R(".4"))
    check("duhamel", (R(".22")+R(".164"))*R(".415")+R(".063")*R(".18")+R("1.5")*R(".4")*R(".31")*R(".20")+R(".032")*T/8 < R(".22"))
    check("energy", R(".004")*ph**2+((R(".22")+R(".164"))*R(".415")+R(".93")*R(".03")/2+R(".013")*d)*d+
          (R(".31")**2*R(".13")+R(".31")*e)*R(".032")*T < R(".03")**2/2)
    check("disk", hi+(R(".31")**3+e*R(".31"))*T < R(".13") and R(".31")**2*R(".13")+e*R(".31") < R(".032"))
    check("h", R("1.38")*R(".22") < R(".304") and R(".69")**2 < R(".48") and ph**2*35/18 < R(".24")**2)
    check("reservoir", 3*R(".31")**2 < R(".29") and (R(".29")*R(".032")+e*R(".304"))/2 < R(".0142")
          and R(".29")*R(".0142")+R(".93")*R(".032")**2 < R(".0051") and R(".31")**3*hi**2 < R(".00042") and hi**2 < R(".014"))
    J = R(".0015")*R(".35")+(R(".00042")+3*e*R(".014")*R(".24"))*R(".304")/2+R(".0051")*R(".48")/3+e*(4*R(".24")/3+R(".304")**2/2)
    check("current", J < R(".026"))

    # Enclose the restored energy, including the scaling of Class II.
    mu0 = (1+lo**2-e*ph/lo)/2
    mu1 = (1+hi**2-e*pl/hi)/2
    f0 = (mu0-lam*pl-gam*ph**2)*pl/2+lam*ph**2/4+gam*pl**3/6-R("1.514")*hi**4/4
    f1 = (mu1-lam*ph-gam*pl**2)*ph/2+lam*pl**2/4+gam*ph**3/6-R("1.486")*lo**4/4
    J4, J6 = (S.binomial(4*i, 2*i)/6**i for i in (2, 3))
    dl = 1-4*f1/pl-lam*pl*J4-4*gam*ph**2*J6/3
    dh = 1-4*f0/ph-lam*ph*J4-4*gam*pl**2*J6/3
    check("scale", 0 < f0 <= f1 and -R(".0596") < dl <= dh < -R(".0593"))
    cube, fifth = moments(check)
    A = R(spec["inputs"]["amplitude_max"])
    low, high = lo**2/(2*(3+A**2)), hi**2/6
    check("count_oracle", cube == [12, 12] and fifth == [138, 168, 72, 42])
    scale = R(".033")
    widths = []
    for j, (left, right) in enumerate([(R(".0264"), R(".0266")), (R(".032"), R(".033"))]):
        check(f"correction_{j}", left < low*fifth[j]/cube[j]
              and high*(fifth[j]+fifth[j+2]*A**2)/cube[j] < right)
        widths.append(max(abs(dl-R(".016")*ph+left+scale), abs(dh+R(".016")*ph+right+scale)))
    amplitude = cube[0]*ph*high*S.sqrt(high)
    check("slope", amplitude < R(".000228") and amplitude*(1+A) < R(".000230")
          and amplitude*(1+A)/ph < R(".0015"))
    check("incomplete_cancellation", amplitude*(widths[0]+A*widths[1]) < R(".004")*R(".000230"))
    # Cross-check the backward sign by integrating the population equation.
    t, s, C, B, err, eta, drive = S.symbols("t s C B err eta drive", real=True)
    k = 2*e*T**3/3
    I = -e*drive*t+(-scale*s+err)*t**2
    check("backward", S.expand(S.integrate(-2*e*I, (t, 0, -T))
                               -e**2*drive*T**2-k*(-scale*s+err)) == 0)
    y = B+k*(-scale*s+err)+eta
    pred = forecast(y, t, C, B, k*scale)
    check("forecast", S.expand(pred-C*t**2-s*t+t*(err+eta/k)/scale) == 0)
    check("wrong_sign", S.expand(forecast(y, t, C, B, -k*scale)-s*t).coeff(s) == -2*t)
    # Sufficient native budgets (test points, not calibrated data).
    small, large = R("1e-19"), R("1e-18")
    remainder = R(".004")*R(".000230")+3*R(".026")*T/4
    check("integrated", remainder < R(".0000034"))
    slope = (R(".0000034")+small/k)/scale
    cap_error = R(".000141")*T+R(".064")*T**2
    check("gain", slope < R(".000141") < R(".000225") and cap_error < R(".000000019") < lower)
    mask = k*(scale*R(".000230")+R(".0000034"))
    check("whole_law", 0 < small < mask < large)
    check("ignore", forecast(B, t, C, B, k*scale) == C*t**2)
    return dict(id="R-616", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R615=len(report["checks"]), fifth=fifth,
                current_bound=str(J), normalized_margin=str(remainder),
                gain_budget=str(small), no_gain_budget=str(large), masking_radius=str(mask),
                old_lower=str(lower), new_upper=str(cap_error), scale=str(k*scale),
                scope="Finite exact present, one population read; no detector or physical claim.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/PastCharge.lean"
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
    print(f"PAST-CHARGE: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

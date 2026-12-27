"""T-055-STATE-015: exact transverse moments and conditional margin certificates.

The preparation law, measurable repair, weak estimates and probability
arguments are analytic; no empirical detector or Monte Carlo fit.
"""
import argparse
import json
from itertools import product
from pathlib import Path

import sympy as S

import phase_memory as prev
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-27"
__version_issued__ = "2026-12-27"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-015-contract-v1.json"
PIN = "ac2ebef4f3160555c703575b71e8581093eb1c6fb0267a9a459512d345a39bb5"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-27-four-wave.json"
EXTRA = {
    "claims/C6-SPACETIME-SIGNATURE/notes/geo002-growth-261213-v1.0.tex.txt": "6efa9ea9b4e3ba81c1b92ed5822b30a13aa68c5a5969f596f713fe8b24ea89b3",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo002.json": "b87a709c40034f0f59631a2102b840dc7d478b08e9e7c29342fb80ff0afaad49",
    "claims/C6-SPACETIME-SIGNATURE/notes/spatial-stability-261214-v1.0.tex.txt": "9ee6770234576ab838fba3af391952f1b619981df3596f7b0f25db83f1161a53"
}
read, digest = prev.read, prev.digest


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    spec = read(CONTRACT)
    for path, expected in (spec["source_sha256"] | EXTRA).items():
        assert digest(ROOT / path) == expected, path
    parent = prev.verify()
    R = S.Rational
    checks = {}

    def check(name, value):
        assert value, name
        checks[name] = True

    A, F, t0, T, err = (R(spec["inputs"][k]) for k in
                        ("amplitude_max", "excursion", "left", "right", "absolute_endpoint_error"))
    check("frozen", [str(t0), str(T)] == parent["window"] and str(err) == parent["error"]
          and 0 < A < 1 and 0 < F < 1)
    # Unit transverse lattice: phases z,w, amplitudes 1,1,1,a.
    a, z, w, u, v, q = S.symbols("a z w u v q", nonzero=True)
    x, y = (z+1/z)/2, (w+1/w)/2
    modes = [(s*i, s*j, S.sympify(b)*h**s/2) for i, j, b, h in
             [(1, 0, S.Integer(1), S.Integer(1)),
              (0, 1, S.Integer(1), S.Integer(1)), (1, 1, 1, z), (1, -1, a, w)]
             for s in (-1, 1)]
    poly = sum(b*u**i*v**j for i, j, b in modes)

    def coefficient(n, target=(0, 0)):
        return sum(S.prod(b for _, _, b in terms) for terms in product(modes, repeat=n)
                   if (sum(i for i, _, _ in terms), sum(j for _, j, _ in terms)) == target)

    raw = [S.expand(coefficient(n)) for n in range(1, 5)]
    for k, m in enumerate(raw, 1):
        check(f"laurent_{k}", S.expand(poly**k).coeff(u, 0).coeff(v, 0).expand() == m)
    norm = (3+a**2)/2
    D = R(5, 2)+(3*a**2-a**4+12*a*q)/(3+a**2)**2
    check("zero_and_rms", raw[0] == 0 and raw[1] == norm)
    check("cubic", S.expand(raw[2]-R(3, 2)*(x+a*y)) == 0)
    check("quartic", S.cancel(raw[3]-norm**2*D.subs(q, x*y)) == 0)
    check("fourth_increases", S.cancel(D.diff(a)-18*(a+2*q)*(1-a**2)/(3+a**2)**3) == 0)
    check("involution", all(S.expand(m.subs({z: -z, w: -w})-(-1)**k*m) == 0
                            for k, m in enumerate(raw, 1)))
    check("edge_leak", S.expand(coefficient(2, (1, 0))-(z+a*w)/2) == 0)
    # A subset in the prior, never bins of the measured present.
    cut = F*(D.subs({a: A, q: 1})-R(5, 2))
    frac, arc = R(".997"), R(".06")
    check("positive_subset", 0 < frac < 1 and 0 < arc < 1 and
          12*A*frac*(1-arc**2)/(3+A**2)**2 > cut)
    prob = (1-frac)*(arc/R(22, 7))**2
    check("prior_mass", prob > R(1, 10**6))
    qmin = (9*cut-3*A**2)/(12*A)
    check("visible_selection", qmin > R(".9898"))
    check("normalization_loss", (3/(3+A**2))**3 > R(".99995")**2)
    check("atomless_except_null", S.cancel(D.diff(q)-12*a/(3+a**2)**2) == 0)
    origin = read(next(k for k in EXTRA if k.endswith(".json")))
    rlo, rhi = map(R, origin["r"])
    check("r_bracket", origin["id"] == "R-593" and origin["checks"]["root"]
          and R(".117") < rlo < rhi < R(".12"))
    plo, phi = [R(43, 216)-2*r**2 for r in (rhi, rlo)]
    e = R(read(next(k for k in spec["source_sha256"] if k.endswith("EXCH-001-contract-v1.json")))
          ["model"]["inserted_parameters"]["epsilon"])
    max_dev = (3*A**2+A**4+12*A)/9
    shift = (R(3, 2)+max_dev)*rhi**4/4+e*phi*rhi
    check("uniform_repair", max_dev < R(".014") and shift < R(".0015"))
    check("endpoints", -R(".003")+shift < 0 < R(".0022"))
    scale = S.sqrt(R(2, 3))
    check("wiener", (3+A)*scale*rhi < R(".3"))
    check("third_size", (1+A)*scale*rhi**3 < R(".0015"))
    lo, hi = R(".000225"), R(".000230")
    check("selected_slope", lo < plo*scale*rlo**3*R(".99995")*qmin
          and (1+A)*phi*scale*rhi**3 < hi)
    rem = R(parent["remainder"])
    check("inherited_time", rem == R(".064") and
          R(parent["frozen"])+T*R(parent["drive"]) < rem)
    # Fiberwise centered L2 products: +/- perturbations need no independence.
    h, j, b, c = S.symbols("h j b c")
    check("signed_geometry", S.expand(2*(h+j)*(h+b)-h**2+j**2+b**2-(h+j+b)**2) == 0)
    check("ideal_geometry", S.expand((h+j)*(h+b)-(h+(j+b)/2)**2+((j-b)/2)**2) == 0)
    rho = rem*T
    rate = lo*(lo-2*rho)
    budget = rho+err/t0
    signed = lo**2/2-budget**2
    check("uniform_gap", 0 < signed < rate and signed*t0**2 > R("1.36e-16"))
    check("ideal_gap", lo > rho and rate*t0**2 > R("4.70e-16"))
    start = R(3, 25000)
    relative = err/start
    late = (rate-2*relative*(hi+rho)-relative**2)*start**2
    check("late_accuracy", t0 < start < T and late > 0)
    check("aligned_identity", S.expand((h+c)*(j+c)-2*h*j-2*c**2+(h-c)*(j-c)) == 0)
    excess = 2*err**2-(hi*t0-err+rem*t0**2)**2
    check("early_failure", hi > lo > err/t0 and excess > 0)
    return dict(id="R-614", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R613=len(parent["checks"]),
                moments=list(map(str, raw)), probability_lower=str(prob), cut=str(cut),
                q_lower=str(qmin), slope_bounds=[str(lo), str(hi)], remainder=str(rem),
                ideal_floor=str(rate*t0**2), robust_floor=str(signed*t0**2),
                late_start=str(start), late_margin=str(late), early_excess=str(excess),
                scope="Exact present, a.e. on the selected records; no physical prior.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/FourWave.lean"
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
    print(f"FOUR-WAVE: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

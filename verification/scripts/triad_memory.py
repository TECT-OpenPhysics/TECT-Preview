"""R-607. Triad transfer checks for native prediction at fixed levels.

The actual time bootstrap and the prediction quantifier are analytic.
Compare Laurent moments with an independent signed convolution in the
projected transverse lattice. Rerun the R-606 control and its dependencies.
"""
from collections import Counter
from itertools import product
import argparse
import json
from pathlib import Path

import sympy as S

import carrier_band as prior
import pah_v2_gd001_lean as harness

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-006-contract-v1.json"
PIN = "737026bd65921395f298466fd045a4786ccac85c9bd29b9203240c95d2be57ac"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-15-triad-memory.json"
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

    R = S.Rational
    x, y = S.symbols("x y", nonzero=True)
    wave = (x+1/x+y+1/y+x*y+1/(x*y))/2
    raw = [S.expand(wave**n).coeff(x, 0).coeff(y, 0) for n in range(1, 5)]
    check("moments", raw == [0, R(3, 2), R(3, 2), R(45, 8)])
    scale = 1/S.sqrt(raw[1])
    m3, m4 = [S.simplify(raw[n-1]*scale**n) for n in (3, 4)]
    check("normalized", m3 > 0 and m3**2 == R(2, 3) and m4 == R(5, 2))

    # Separate lattice-sum implementation. Each unit represents 2K.
    modes = [(i, j) for i, j in product(range(-1, 2), repeat=2)
             if (i or j) and i*j >= 0]

    def convolve(points, n):
        return Counter((sum(i for i, j in ww), sum(j for i, j in ww))
                       for ww in product(points, repeat=n))

    dc = (0, 0)
    check("independent_moments", all(R(convolve(modes, n)[dc], 2**n) == val
                                     for n, val in enumerate(raw, 1)))
    cube = convolve(modes, 3)
    kept = {k for k in cube if max(map(abs, k)) <= 1}
    check("all_nine", kept == set(product(range(-1, 2), repeat=2)))
    check("reject_three_wave_closure", (1, -1) not in modes and (1, -1) in kept)
    check("reject_aliasing", cube[(3, 3)] > 0 and (3, 3) not in kept)
    check("remove_diagonal", not convolve([k for k in modes if k[0] != k[1]], 3)[dc])
    for K in (2, 5, 17):  # boundary fixtures, not a cutoff limit
        support = {2*K*max(abs(i), abs(j)) for i, j in modes}
        check(f"boundary_{K}", min(support) > 2*K-1 and max(support) == 2*K)
    r, p, c, u, w = S.symbols("r p c u w", real=True)
    for sign in (-1, 1):
        # b_t=-i(b^2 conjugate(b)-e h) in the initial DC component.
        amp = sign*S.I*r*scale/2
        slope = -S.I*(cube[dc]*amp**2*S.conjugate(amp) - e*u**2)
        check(f"conversion_{sign}", S.simplify(S.re(slope)-sign*m3*r**3) == 0)
        # Current of a constant phase times a real wave, with real derivative.
        check(f"current_{sign}", S.im(S.conjugate(amp*u)*amp*w) == 0)
    check("orbit_gap", S.expand(2*p*(1-c)+4*r**2*c**2-4*r**2
                                  -2*(1-c)*(p-2*r**2*(1+c))) == 0)
    check("energy_shift", S.expand((m4-1)*r**4/4-3*r**4/8) == 0)

    # R-603 sign oracles and enclosing interval, inherited through R-606.
    lo, hi = R(".117"), R(".12")
    s = R(43, 216)
    pl, ph = R(".17"), R(".18")
    check("level", 4*hi**2 < pl < s-2*hi**2 < s-2*lo**2 < ph)
    shift = (m4-1)*hi**4/4+e*ph*hi
    check("polarization", 0 < shift < R(".0015") < R(".003"))
    check("exchange", e == R(1, 16) and all(R(exch[k]) == 1 for k in ("omega", "u")))
    check("cubic_range", pl*lo**3*m3 > R(".00022") and m3*hi**3 < R(".0015"))
    check("initial_sup", ph*8/3 < R(".7")**2 and ph*8/3 < R(".5")
          and 3*scale*hi < R(".3"))

    def param(key):
        return R(str(params[key]))

    check("principal", param("Y") == 1 and param("eta_shell") == 0 and param("Lx") == 16)
    check("fourth_initial", (4*R(".16"))**2*S.sqrt(ph) < R(1, 2))
    check("axial_derivative", R(1+32, 4) < 3**2)
    matrix, derivative = 3*R(".005")*6**2, 3*R(".005")*2*6*14
    check("class_II", matrix == R(".54") and derivative == R("2.52"))
    work = ((abs(param("Z"))+1+abs(param("lambda"))+param("gamma"))/2
            +2*e+matrix/2+R(3, 2)*derivative*3/2)
    check("duhamel", work+R(1, 2) < 9)
    d = R(9, 500)
    check("bootstrap", d**2+32*d*S.sqrt(d) < R(".3")**2)
    b4sq, bmax, speed = R(".45"), R(".3"), R(".47")
    check("reservoir", b4sq**2 > R(".2") and (1+b4sq)*bmax+e/2 < speed)
    check("cubic_l1", b4sq+bmax*S.sqrt(b4sq)+bmax**2 < R(".75"))
    cost = speed*(R(".5")+R(".75"))/2+9*R(".0015")+9*e
    check("remainder", cost < R(".9"))
    left, right = R(1, 10000), R(1, 8000)
    lower = min(R(".00022")*t-R(".9")*t**2 for t in (left, right))
    noise = R(1, 10**8)
    check("window", 0 < left < right <= R(1, 500) and lower == R(13, 10**9))
    check("noisy_gap", 2*(lower-noise) == R(6, 10**9))
    check("outside_budget", R(".00022")/500-R(".9")/500**2 < 0)
    return dict(id="R-607", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R606_checks=len(inherited["checks"]),
                moments=list(map(str, raw)), shifted_energy_upper=str(shift),
                lower_order_upper=str(work), remainder_upper=str(cost),
                window=[str(left), str(right)], signed_floor=str(lower), absolute_noise=str(noise),
                scope="Exact algebra and envelopes only; see the proof for flow and non-closure.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/TriadMemory.lean"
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
    print(f"TRIAD-MEMORY: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

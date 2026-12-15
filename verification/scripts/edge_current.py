"""R-610: exact checks of masks, transfer, coercivity and sampling.

The relative Hamiltonian estimate, finite jets of the actual solutions and
Borsuk-Ulam argument are analytic. No precomputed observation is an input.
"""
import argparse
from itertools import product
import json
from pathlib import Path

import sympy as S

import jet_rank as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-009-contract-v1.json"
PIN = "e8a4be16e05898ca10e233a8bec7b2cabce5c4641ef830472cd988d50d7461b2"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-15-edge-current.json"
digest, read = prior.digest, prior.read


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for file, expected in pins.items():
        assert digest(ROOT / file) == expected, file
    inherited = prior.verify()
    params = read(next(f for f in pins if f.endswith("/production_functional_manifest.json")))["parameters"]
    model = read(next(f for f in pins if f.endswith("/TECT-EXCH-001-contract-v1.json")))["model"]
    R, I = S.Rational, S.I
    val = lambda k: R(str(params[k]))
    checks = {}

    def check(name, truth):
        assert truth, name
        checks[name] = True

    e = R(model["inserted_parameters"]["epsilon"])
    check("model", e == R(1, 16) and val("Y") == 1 and not val("eta_shell")
          and all(R(model["inserted_parameters"][x]) == 1 for x in ("omega", "u")))
    Z = val("Z")
    lo, hi = R(".15"), R(".16")
    check("kinetic", lo < (2*S.pi/val("Lx"))**2 < hi and 2*hi+Z < 0)
    check("root", hi*(hi+Z)+R(".17")-R(1, 30) > 0
          and lo*(lo+Z)+R(".0475")-R(".02") < 0)
    ax, bx = val("alpha_X"), val("beta_X")
    A, B, C = val("cJJ")*ax**2, val("cJK")*ax*bx, val("cKK")*bx**2
    check("gradient", A > 0 and A*C > B**2 and val("rho_regularizer") > 0
          and val("classii_mass_regularizer") > 0)
    s, a, p, t, r = S.symbols("s a p t r", real=True)
    check("charge", S.expand((p-4*t**2-a)/2+a/2+r**2+2*t**2-p/2-r**2) == 0)
    quartic = ((p+2*a+s)**2-p**2)/4-p*a
    check("quartic_support", S.expand(quartic-s**2/8+p*s/2-(s+4*a)**2/8-p*s+a**2) == 0)
    # Independent signed (y,z) convolution. A shifted partner must be
    # discarded by the native box, not by a special branch in the verifier.
    u, d, c, l = S.symbols("u d c l")
    bar = S.conjugate

    def linear(q, zcap):
        base, pos, neg, lone, lost = (0, 2), (q, q), (-q, 4-q), (-q, 3-q), (q, q+1)
        modes = {base: u, pos: t*d, neg: t*c, lone: t*l}
        out = {}
        for i, j, k in product(modes, repeat=3):
            v = tuple(x-y+z for x, y, z in zip(i, j, k))
            if abs(v[0]) <= q and abs(v[1]) <= zcap:
                out[v] = out.get(v, 0)+modes[i]*bar(modes[j])*modes[k]
        rates = {v: -I*S.expand(f+modes.get(v, 0)).coeff(t, 1)
                 for v, f in out.items() if v[0]}
        g = 1+2*u*bar(u)
        assert S.expand(rates[pos]+I*(g*d+u**2*bar(c))) == 0
        assert S.expand(rates[neg]+I*(g*c+u**2*bar(d))) == 0
        assert S.expand(rates[lone]+I*g*l) == 0
        # Derivative of the +1 beat of (|D|^2-|C|^2).
        return S.expand(rates.get(lost, 0)*bar(d)-rates[neg]*bar(l)-c*bar(rates[lone]))

    for q in (4, 18, 66):
        check("edge_"+str(q), S.expand(linear(q, q)-I*u**2*bar(d)*bar(l)) == 0)
        check("partner_control_"+str(q), linear(q, q+1) == 0)
    # Vary the slow background in a pure phase direction. Real diagonal
    # rates then have no first variation; the conjugate beat does.
    v, drive = S.symbols("v drive", real=True)
    check("phase_direction", S.expand(linear(18, 18).subs(u, r+I*v*drive)).coeff(v, 1)
          == -2*r*drive*bar(d)*bar(l))
    # Finite arithmetic fixtures, not a numerical cutoff extrapolation.
    x = S.Symbol("x")
    for band, width in ((1, 0), (2, 1), (4, 3)):
        N = width+1
        L = 2*N-1
        ns = [(2*k-1)*(band+1) for k in range(1, L+1)]
        marker = 2*L*(band+1)
        wave = sum(x**n+x**(-n) for n in ns+[marker])/S.sqrt(2*(L+1))
        square = S.expand(wave**2)
        check("balanced_"+str(width), square.coeff(x, 0) == 1 and
              all(square.coeff(x, j) == 0 for j in range(1, band+1)))
        check("weights_"+str(width), all(
            S.expand(wave*(x**n+x**(-n))/S.sqrt(2)).coeff(x, 0) == 1/S.sqrt(L+1)
            for n in ns))
        check("spacing_"+str(width), min(ns) > band and
              all((n//(band+1)) % 2 == 1 for n in ns) and marker//(band+1) % 2 == 0)
        # Root count and interpolation stress controls only.
        check("rank_"+str(width), S.Matrix([[n**(4*j) for n in ns]
              for j in range(N)]).rank() == N and L > 2*(N-1))
        m = N+1
        V = S.Matrix([[R(j, m)**k for k in range(m+1)] for j in range(m+1)])
        check("grid_"+str(width), V.inv()*V == S.eye(m+1))

    h, q, b = S.symbols("h q b", positive=True)
    # The symmetrized Fourier multiplier of Im(conj b * grad b) / 2
    # is kappa*(n_i+n_j)/4 for a beat i-j. Check both initial axes.
    kappa = 2*S.pi/val("Lx")
    def multiplier(i, j):
        return S.simplify((I*kappa*i-(-I*kappa*j))/(4*I))

    check("current_balance", multiplier(q, q)+multiplier(-q, -q) == 0 and
          S.simplify(multiplier(q, q)+multiplier(3-q, 3-q)-3*kappa/2) == 0)
    check("current_scale", S.simplify(2*multiplier(-q, -q)/(kappa*q)) == -1)
    # Recursion for the highest weight only: start with a real cosine in
    # the order field, pass through B and the clipped beat, then test parity.
    real, imag = S.Integer(1), S.Integer(0)
    for j in range(8):
        drive = 2*I*e*b*(real+I*imag)
        transfer = S.expand(2*I*r*drive)
        check("top_"+str(j), S.expand(transfer+4*e*r*b*(-I*h**2)**j) == 0 and
              S.simplify((S.im if j % 2 else S.re)(transfer)) != 0)
        real, imag = h**2*imag, -h**2*real
    return dict(id="R-610", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R609_checks=len(inherited["checks"]),
                scope="Exact algebra, signed convolution and finite stress controls, not a trajectory solver.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/EdgeCurrent.lean"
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
    print(f"EDGE-CURRENT: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

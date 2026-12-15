"""R-609. Exact finite checks for the phase-to-output rank proof.

The analytic induction, topology and genuine solution-germ conclusion are in
the note. Symbolic principal parts are not a replacement dynamics.
"""
import argparse
import json
from math import comb
from pathlib import Path

import sympy as S

import cubic_memory as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-008-contract-v1.json"
PIN = "28cf2f711ef7a1c4d048e06a2468e6fb99b8482ecf81f6bbda0f70b7c45c993e"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-15-jet-rank.json"
digest, read = prior.digest, prior.read


def verify():
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(CONTRACT)["source_sha256"]
    for file, expected in pins.items():
        assert digest(ROOT / file) == expected, file
    inherited = prior.verify()
    params = read(next(f for f in pins if f.endswith("/production_functional_manifest.json")))["parameters"]
    checks = {}

    def check(name, truth):
        assert truth, name
        checks[name] = True

    R, I = S.Rational, S.I
    val = lambda key: R(str(params[key]))
    Y, Z, mass, lam, gamma, lock = map(val, ("Y", "Z", "r", "lambda", "gamma", "k_lock"))
    check("reference", Y == 1 and Z == R("-.9252754126") and mass == R(".4740336473")
          and not val("eta_shell") and val("rho_regularizer") > 0 and val("classii_mass_regularizer") > 0)
    diag = [R(str(x))+lock for x in params["family_masses"]]
    A = S.diag(*diag)-S.ones(3)*lock/3
    low = R(".02")
    check("coercive", min(diag) > low and lock*sum(1/(x-low) for x in diag)/3 < 1)
    check("mass_independent", A.charpoly().as_poly().count_roots(-S.oo, low) == 0
          and sum(A)/3 == R(1, 30))
    a, b = S.symbols("a b", real=True)
    v = S.Matrix([a/S.sqrt(2), a/S.sqrt(2), b])
    q = S.expand(v.dot(A*v))
    check("mass_arc", S.expand(q - (R(".065")*a*a+R(".17")*b*b-R(".1")*S.sqrt(2)*a*b)) == 0)
    derivative = S.expand(q.diff(a)*b-q.diff(b)*a)
    check("mass_derivative", S.expand(derivative+R(".105")*2*a*b
          +R(".1")*S.sqrt(2)*(b*b-a*a)) == 0)
    lo, hi, L = R(".17"), R(".18"), R(".004")
    q4 = lam*R(17, 18)/4
    q6 = gamma*R(59, 18)/6
    g0 = -R(".22")/6+q4*hi+(A[2, 2]-sum(A)/3)/2
    g1 = -R(".18")/6+q4*lo+q6*hi**2+(R(".0475")-low)/2+L*hi
    check("signs", q4 < 0 < q6 and g1 < 0 < g0 and
          q.subs({a: 1/S.sqrt(2), b: 1/S.sqrt(2)}) < R(".0475"))
    check("regular_root", R(".1")*S.sqrt(2) > R(".105") and -R(".105")/2+4*L*hi < 0)
    delta, p, n, y, h, phi = S.symbols("delta p n y h phi", real=True)
    charge = -3*lam/(4*gamma)
    check("charge", S.expand(((p-n*delta**2)+n*delta**2)/2+(charge-p)/2)*val("Lx")**3
          == R(11008, 27))
    # Independent Laurent test of the normalized standing wave and gradient.
    x = S.Symbol("x")
    f = (x+1/x)/S.sqrt(2)
    dx = I*n*x*S.diff(f, x)
    avg = lambda z: S.expand(z).coeff(x, 0)
    check("moments", avg(f) == 0 and avg(f*f) == 1 and avg(dx*dx) == n*n)
    z = S.exp(I*phi)
    check("phase_independent_D4", S.simplify(S.diff((h*y)**2*z*S.conjugate(z)*avg(f*f), phi)) == 0)
    check("first_jet", S.simplify(S.diff(S.re(-2*I*h**2*y**2*z*z), phi).subs(phi, S.pi/8)
          -2*S.sqrt(2)*h**2*y**2) == 0)
    # Independent real two-coordinate recursion vs complex binomial convolution.
    # Common positive factors r and h^(2j) stripped from the leading coefficient.
    c, s = S.symbols("c s", real=True)
    series = [(c, s)]
    signs = []
    for j in range(1, 9):
        u, vj = series[-1]
        series.append((vj, -u))
        prod = sum(comb(j, k)*(series[k][0]*series[j-k][0]-series[k][1]*series[j-k][1])
                   for k in range(j+1))
        slope = S.expand(-s*prod.diff(c)+c*prod.diff(s))
        evaluated = S.simplify(slope.subs({c: S.cos(S.pi/8), s: S.sin(S.pi/8)}))
        top = S.re(2*I*(1+I)/S.sqrt(2)*(-2*I)**j)
        check("real_convolution_"+str(j), evaluated == top != 0)
        signs.append(int(S.sign(top)))
    check("four_cycle", signs[:4] == signs[4:] and sum(signs[:4]) == 0)
    # Hostile zero controls: the undifferentiated even leading term at pi/4
    # vanishes; too little spacing exposes low beats. These are not new flows.
    check("phase_trap", S.re(I*(-2*I)**2) == 0 and S.re(2*I*I*(-2*I)**2) != 0)
    def beat(n1, n2):
        return S.expand(f.subs(x, x**n1)*f.subs(x, x**n2)).coeff(x, 1)

    check("spacing_trap", beat(4, 5) == R(1, 2) and beat(4, 6) == 0)
    check("fold_trap", beat(4, 4) == 0 and avg(f.subs(x, x**4)**2) == 1
          and S.expand(f.subs(x, x**4)**2).coeff(x, 8) == R(1, 2))
    # Exact finite stress fixtures; the proof for all labels uses root count.
    for M, d in ((0, 0), (1, 1), (3, 4)):
        N = d+4
        labels = [(M+1)*k for k in range(1, 2*N+2)]
        K = (2*d+9)*(M+1)
        check(f"spacing_{M}_{d}", max(labels) == K and min(labels) > M
              and all(abs(i-j) > M for i in labels for j in labels if i != j)
              and all(i+j > M for i in labels for j in labels))
        # Test even with dense adverse lower terms, not an EXCH trajectory.
        rows = S.Matrix([[signs[j-1]*i**(4*j)+sum((-1)**k*(k+j)*i**(2*k)
                         for k in range(2*j)) for i in labels] for j in range(1, N+1)])
        check(f"rank_{M}_{d}", rows.rank() == N > d+3 and len(labels) > 2*N)
    return dict(id="R-609", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R608_checks=len(inherited["checks"]),
                normalized_g0_lower=str(g0), normalized_g1_upper=str(g1), leading_signs=signs,
                scope="Exact algebra and stress checks; rank and history theorem in note.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean-cache", type=Path)
    parser.add_argument("--write-run", action="store_true")
    opt = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    report = verify()
    if opt.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/JetRank.lean"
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
    print(f"JET-RANK: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if opt.lean_cache else 'not rerun'})")


if __name__ == "__main__":
    main()

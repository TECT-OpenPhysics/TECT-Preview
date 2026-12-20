"""T-055-STATE-012: instrument eligibility checks, not an EXCH detector model."""
import argparse
import hashlib
import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import sympy as S

__version__ = "1.0.0"
__first_issued__ = "2026-12-20"
__version_issued__ = "2026-12-20"

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-012-contract-v1.json"
PIN = "0ff9a8aa3c7903abfae1f21f73b6567edf1b3bcd928bbb4bda8dcc1cf625ec1f"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-20-parity-readout.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def verify():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    assert digest(ROOT / CONTRACT) == PIN
    pins = read(ROOT / CONTRACT)["source_sha256"]
    for file, expected in pins.items():
        assert digest(ROOT / file) == expected, file
    model = read(ROOT / next(x for x in pins if x.endswith("EXCH-001-contract-v1.json")))["model"]
    checks = {}

    def check(name, condition):
        assert condition, name
        checks[name] = True

    # Differentiate the unprojected reservoir energy in Cartesian coordinates.
    # The actual flow still requires the original orthogonal box projection.
    par = model["inserted_parameters"]
    e, omega, u = (S.Rational(par[k]) for k in ("epsilon", "omega", "u"))
    x, y, a, b = S.symbols("x y a b", real=True)
    sigma = x*x+y*y
    energy = omega*sigma/2+u*sigma**2/4-e*(x*a+y*b)
    grad = energy.diff(x)+S.I*energy.diff(y)
    check("canonical_gradient", S.expand(grad-(omega+u*sigma)*(x+S.I*y)+e*(a+S.I*b)) == 0)
    check("cubic_not_saturating", S.degree(grad, x) == 3 and grad.expand().coeff(x, 3) > 0)
    check("exchange_phase_sensitive", S.expand(2*(x*energy.diff(y)-y*energy.diff(x))
                                               +2*e*(x*b-y*a)) == 0)

    # Ideal pair-loss channel conditional on Poisson site counts.
    m, z = S.symbols("m z", real=True, positive=True)
    gen = S.exp(m*(z-1))
    odd = (gen.subs(z, 1)-gen.subs(z, -1))/2
    check("odd_series", S.simplify(odd-S.exp(-m)*S.sinh(m).rewrite(S.exp)) == 0)
    check("vacuum", odd.subs(m, 0) == 0)
    check("plateau", S.limit(odd, m, S.oo) == S.Rational(1, 2))
    check("slope", S.simplify(odd.diff(m)-S.exp(-2*m)) == 0)
    check("inverse_condition", S.limit(1/odd.diff(m), m, S.oo) == S.oo)
    check("order_matters", odd.diff(m, 2).is_negative is True)
    # Independent direct enumeration of the exponential series coefficients.
    for j in range(1, 9):
        coeff = sum(S.Rational((-1)**(j-k), S.factorial(k)*S.factorial(j-k))
                    for k in range(1, j+1, 2))
        check(f"odd_coefficient_{j}", odd.diff(m, j).subs(m, 0) == S.factorial(j)*coeff)

    # Hostile fixtures: artificial count laws, not preparations of EXCH.
    # First pair respects counts <=2 in each bin and fixed total two.
    # Second pair preserves the full quadratic moment matrix and total three.
    laws = [({1: 1}, {0: 1, 2: 1}), ({0: 1, 2: 3}, {1: 3, 3: 1})]
    snapshots = []
    for degree, pair in enumerate(laws, 1):
        total = degree+1
        outputs, moments = [], []
        for law in pair:
            counts = {(k, total-k): F(v, sum(law.values())) for k, v in law.items()}
            assert all(min(ij) >= 0 and sum(ij) == total for ij in counts)
            outputs.append(sum(q*(i % 2) for (i, _), q in counts.items()))
            moments.append([sum(q*i**a*j**b for (i, j), q in counts.items())
                            for a, b in product(range(degree+1), repeat=2) if a+b <= degree])
        check(f"identical_moments_{degree}", moments[0] == moments[1])
        check(f"opposite_parity_{degree}", set(outputs) == {0, 1})
        snapshots.append(dict(total=total, degree=degree, moments=list(map(str, moments[0])),
                              odd=list(map(str, outputs))))
    return dict(task="T-131", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, count_laws=snapshots,
                scope="Synthetic counting controls, not EXCH states, actual detector calibration or prediction.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    report = verify()
    if args.write_run:
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(report, indent=2)+"\n")
    elif read(RUN) != report:
        raise ValueError("Run drift")
    print(f"PARITY-READOUT: PASS ({len(report['checks'])} checks; no physical admission)")


if __name__ == "__main__":
    main()

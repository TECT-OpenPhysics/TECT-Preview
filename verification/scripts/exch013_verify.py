"""Replay the source pins and exact phase tests of the EXCH-013 correction audit."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import sympy as s

from exch012_verify import PINS as PARENT_PINS, P1

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    **PARENT_PINS,
    "strategy/physical-candidates/TECT-EXCH-012-combined-correction-v1.json":
        "99c3e56427b42d6b6c0877fd67d81ae2b9f59762f2fcc47fcda664033271776f",
    "verification/scripts/exch012_verify.py":
        "7f27139fd508f53a33ac105bb857503f5bb228795b968eff963369d15d08017a",
}
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-03-exch013.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay():
    for path, expected in PINS.items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Changed pinned source: {path}")
    parameters = json.loads((ROOT / P1).read_text(encoding="utf-8"))["parameters"]

    def rat(key):
        return s.Rational(str(parameters[key]))

    d = rat("rho_regularizer")
    denom = rat("M_X")**2 + rat("classii_mass_regularizer")
    a = rat("cJJ") * rat("alpha_X")**2 / denom
    b = rat("cJK") * rat("alpha_X") * rat("beta_X") / denom
    c = rat("cKK") * rat("beta_X")**2 / denom
    rho, A = s.symbols("rho A", positive=True)
    F = a + 2*b*d/(rho+d) + c*(d/(rho+d))**2
    df = s.diff(F, rho)
    fa, dfa = (expr.subs(rho, A*A) for expr in (F, df))
    checks = {}

    def check(name, condition):
        if not bool(condition):
            raise AssertionError(name)
        checks[name] = True

    check("pinned_floors_and_quartic_coefficient_positive",
          min(a, b, c, d, rat("classii_mass_regularizer"), rat("Y")) > 0)
    x, y = s.symbols("x y", real=True)
    coeff = 2*F.subs(rho, (A+x)**2+y*y)*(A+x+s.I*y)**2
    linear = (4*A*fa+2*A**3*dfa)*(x+s.I*y)+2*A**3*dfa*(x-s.I*y)
    check("complex_coefficient_linearization", all(
        s.cancel(s.diff(coeff, var).subs({x: 0, y: 0}) - s.diff(linear, var)) == 0
        for var in (x, y)))

    t = s.Symbol("t", real=True)
    wj, wk, wm = s.symbols("omega_j omega_k omega_m", real=True)
    for sign, key in [(-1, "minus"), (1, "plus")]:
        phase = wj+wk+sign*wm
        coeff_phase = s.exp(s.I*sign*wm*t)
        pair_phase = s.exp(s.I*wj*t)*s.exp(s.I*wk*t)
        derivative = s.diff(coeff_phase, t)*pair_phase + coeff_phase*s.diff(pair_phase, t)
        check(f"joint_{key}_derivative_is_own_phase",
              s.simplify(derivative - s.I*phase*coeff_phase*pair_phase) == 0)
        check(f"joint_{key}_free_resonant_derivative_zero",
              s.simplify(derivative.subs(wm, -sign*(wj+wk))) == 0)

    n = s.Symbol("n", integer=True, positive=True)
    phases = [s.Poly(1+(n+1)**4+sign*n**4, n) for sign in (-1, 1)]
    check("low_high_phase_degrees_and_positive_coefficients",
          [poly.degree() for poly in phases] == [3, 4]
          and all(min(poly.all_coeffs()) > 0 for poly in phases))
    cosine_support = sum(s.expand(sum(sign*mode for sign, mode in zip(signs, (1, n, n+1)))) == 0
                         for signs in product((-1, 1), repeat=3))
    check("low_high_cosine_average", s.Rational(cosine_support, 8) == s.Rational(1, 4))
    alpha_exponent = -s.Rational(5, 2)  # The preparation fixed in EXCH-012.
    primitive_exponent = alpha_exponent - 1  # One high factor of S.
    check("divergent_derivative_small_primitive",
          primitive_exponent < 0 < primitive_exponent + phases[1].degree())

    j, k = s.Matrix([2, 1, 0]), s.Matrix([-2, 2, 2])
    m = j+k
    j2, k2, m2 = (v.dot(v) for v in (j, k, m))
    check("three_dimensional_quartic_resonance", j2**2+k2**2 == m2**2 and min(j2, k2) > 0)
    check("quadratic_detuning_not_discarded", j2+k2 != m2)

    # Direct Fourier expansion of the symmetric bilinear density Hessian:
    # gradient of z*bar(w), derivative of F, and -F' Delta(rho).
    gradient_part = 2*A*fa*(-j.dot(k)) + A*fa*m.dot(j+k)
    coefficient_part = A**3*dfa*(-j.dot(k)) + A**3*dfa*m2
    bare = A*fa*(j2+k2) + A**3*dfa*(m2-j.dot(k))
    check("bare_symbol_independent_gradient_expansion", s.cancel(gradient_part+coefficient_part-bare) == 0)
    bare_at_test_A = s.cancel(bare.subs(A, s.Rational(1, 2)))
    check("bare_quartic_resonance_nonzero", bare_at_test_A > 0)
    low, high = s.Matrix([2, 0, 0]), s.Matrix([-1, n, 0])
    near = low.dot(low)**2 + high.dot(high)**2 - (low+high).dot(low+high)**2
    check("nonresonance_without_large_detuning", s.expand(near) == low.dot(low)**2 and near != 0)

    return {
        "id": "EXCH-013", "source_sha256": PINS,
        "verifier_sha256": digest(Path(__file__)), "checks": checks,
        "free_phase_degrees": [p.degree() for p in phases],
        "linearized_free_primitive_power": str(primitive_exponent),
        "bare_test_squared_lengths": [int(j2), int(k2), int(m2)],
        "bare_test_symbol_before_common_factor": str(bare_at_test_A),
        "scope": "Exact coefficient, sign, phase and arithmetic replay only. Weak-path calculus and bounds are analytical; uniqueness was not proved."
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    report = replay()
    if args.write_run:
        with RUN.open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(report, indent=2)+"\n")
    elif report != json.loads(RUN.read_text(encoding="utf-8")):
        raise ValueError("Published audit does not reproduce")
    print(f"EXCH013: PASS ({len(report['checks'])} exact checks; scoped correction, not uniqueness)")

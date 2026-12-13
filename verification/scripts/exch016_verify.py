"""EXCH-016: exact identity and exponent checks, not an analytic proof assistant."""

import argparse
import json
from pathlib import Path

import sympy as s

from exch015_verify import PINS as PARENT, PRE, digest, replay as parent_replay


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch016.json"
PINS = {
    **PARENT,
    PRE+"TECT-EXCH-015-mixed-phase-v1.json":
        "312e214405b75b6ac99fe377d918d2747c8694f0b0788ebda9574f5d97695593",
    "verification/scripts/exch015_verify.py":
        "901ceb6032d0593121be5a49affd9481352b41c2d4d6e4630a15c6b6eb27cab2",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch015.json":
        "1185d1bc596554c83a78953e397d9be899dea3fe7207c17fdc53d95fa83cdbfb",
}


def replay():
    for path, pin in PINS.items():
        if digest(ROOT / path) != pin:
            raise ValueError(f"Changed source: {path}")
    checks = {}

    def check(name, condition):
        if not bool(condition):
            raise AssertionError(name)
        checks[name] = True

    def zero(name, expr):
        check(name, s.factor(expr) == 0)

    prior = parent_replay()
    check("exact_parent_replay", prior == json.loads(
        (ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch015.json")
        .read_text(encoding="utf-8")))
    a, b, c, g, x, y, t = s.symbols("a b c gamma x y t", real=True)
    P = lambda z: z**2-g*z
    E = P(a)+P(b)-P(c)
    zero("shifted_hyperbola", E.subs({b:(y-x)/2, c:(y+x)/2})-P(a)+x*(y-g))
    nodes = s.symbols("x0:4", positive=True)
    for n in (3,4):
        xs = nodes[:n]
        mat = s.Matrix([[z**k for k in range(n-1)]+[g+P(a)/z] for z in xs])
        van = s.prod(v-u for i, v in enumerate(xs) for u in xs[:i])
        zero(f"integer_determinant_main_{n}",
             mat.det()*s.prod(xs)-(-1)**(n-1)*P(a)*van)
    # Solve for the block exponent where the leading determinant reaches scale 1.
    z = s.Symbol("z")
    span = 2*z-1
    block = s.solve(6*span+1-3*z, z)[0]
    band = s.solve(3*span.subs(z,block)+t-block, t)[0]
    low = (1+block)/2
    check("block_top_oracle", low == s.Rational(7,9))
    check("large_D_count_and_curvature", 2*block-1 <= band/2 and band+block < 1)
    check("integer_cell_error", band-(1+s.Rational(1,2))/3 < 0)
    check("block_D_series", s.Rational(1,2)/2-1 < 0)

    # Recover the exact shifted roots and projections, not just the cone limit.
    r, p, q, ell = s.symbols("r p q ell", positive=True)
    u, v = s.sqrt(r*r+P(p)), s.sqrt(r*r+P(p)-P(a))
    zero("root_first", P(a)+P(v+g/2)-P(u+g/2))
    zero("root_crossed", P(p)+P(r+g/2)-P(u+g/2))
    zero("projection_conjugate", (a+u-v)*(u+v)-a*(u+v)-P(a))
    zero("root_projection_derivative", s.diff(u-v,r)*u*v*(u+v)+r*P(a))
    zero("cone_rationalization",
         (1+q-s.sqrt(1-q*q))*(1+s.sqrt(1-q*q))-q*(1+s.sqrt(1-q*q)+q))
    zero("increasing_projection_factor",
         s.diff(P(q)/s.sqrt(q),q)-(3*q-g)/(2*s.sqrt(q)))
    U, V, w = s.symbols("U V w")
    zero("bisector_metric", (U+V)**2/(2+2*w)+(V-U)**2/(2-2*w)
         -(U**2+V**2-2*w*U*V)/(1-w*w))
    # Restrict the exact crossed phase to m0+t*v, |v|=1, ell=k' dot v.
    circ = c+2*q*t+t*t
    B = y-c  # y=|m0-k'|^2
    line = s.Poly(P(p)+P(circ+B-2*ell*t)-P(circ),t)
    zero("no_quartic", line.nth(4))
    zero("cubic_coefficient", line.nth(3)+4*ell)
    zero("quadratic_coefficient", line.nth(2)-2*B+8*q*ell-4*ell**2)
    zero("quadratic_divided_difference_of_cubic",
         (nodes[2]**2+nodes[1]*nodes[2]+nodes[1]**2
          -nodes[1]**2-nodes[0]*nodes[1]-nodes[0]**2)
         /(nodes[2]-nodes[0])-sum(nodes[:3]))
    # C ~ N^2, D <= const*N^max_mod. Optimize length L=N^z from L^3/N.
    max_mod = 2*s.Rational(5,12)
    arc = s.solve(3*z-1,z)[0]
    degree = 1-arc
    weight = degree/2
    onset = weight/2
    check("line_separation", max_mod+1 < 2)
    check("tube_area_remainder", arc+max_mod-2 < 0)
    check("scaled_h2_onset", onset == s.Rational(1,6) and weight-2*onset == 0)
    check("comparison_regularizer", 2+weight == s.Rational(7,3))
    tau, omega = s.symbols("tau omega", positive=True)
    zero("average_identity", s.trigsimp(s.integrate(s.sin(t*omega)/omega,(t,0,tau))/tau
         -2*s.sin(omega*tau/2)**2/(tau*omega**2)))
    check("correct_pinned_sign",
          s.Rational(prior["witness_symbol_limit_before_common_factor"]) > 0)
    return {"id":"EXCH-016", "source_sha256":PINS, "verifier_sha256":digest(Path(__file__)),
            "gamma":prior["gamma"], "checks":checks,
            "powers":{"block_C":str(block), "small_input_C":str(low),
                      "block_D_split_C":str(band), "arc_N":str(arc),
                      "count_N":str(degree), "modulation_C":str(onset),
                      "comparison_s":str(2+weight)},
            "scope":"Identity checks only. The full H2 endpoint and any multimode divergence remain unresolved."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    report = replay()
    if args.write_run:
        with RUN.open("x",encoding="utf-8",newline="\n") as out:
            out.write(json.dumps(report,indent=2)+"\n")
    elif report != json.loads(RUN.read_text(encoding="utf-8")):
        raise ValueError("Run differs from published evidence")
    print(f"EXCH016: PASS ({len(report['checks'])} exact checks; partial estimates only)")

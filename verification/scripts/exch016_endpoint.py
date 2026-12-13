"""R-586 / EXCH-016. Exact algebra and rational interval checks, not a PDE solver."""

import argparse
from fractions import Fraction as F
from itertools import permutations
import json
from math import isqrt, prod
from pathlib import Path

import sympy as s

from exch016_verify import PINS as PARENT, digest, replay as prior
import pah_v2_gd001_lean as harness


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch016-endpoint.json"
PINS = {
    **PARENT,
    "verification/lean/Tect/ExchangeIncidence.lean":
        "0dabc500124655c4c61f68d156b52d5d17ac0de0682ee99d86654ecfcd6267b3",
    "claims/C6-SPACETIME-SIGNATURE/notes/mixed-endpoint-261213-v1.0.tex.txt":
        "e571669a0ebdc6b4ac453fe9614b055b418261328a3490276202db38de9b4707",
    "claims/C6-SPACETIME-SIGNATURE/notes/mixed-endpoint-261213-v1.0.pdf":
        "16e41ba422a3ce3bb5ba014d255db929feb64404662dc4e32a89eea1914c1dfd",
    "strategy/physical-candidates/TECT-EXCH-016-crossed-output-v1.json":
        "8e1842399e6cee122d17a35663e214847200fd2f5f21ac27c9f709d225db8629",
    "verification/scripts/exch016_verify.py":
        "18d8d4a09aec6754d5f3729d3921809d82b03f782c3406d47bbb85dddd80db52",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch016.json":
        "cf29a95da1a3b8dbff0692d363e9ab48ae08320f9584d4d66a246545fe2665d5",
    "verification/scripts/pah_v2_gd001_lean.py":
        "76035cd98d8bba5907776c509b7b0c9afc72e68c5c84bc588611832c6dfecf32",
}


def interval_minor(k):
    """Independent finite stress test: enclose a mixed sqrt determinant from below."""
    # Deliberately uneven test nodes. Neither data nor an asymptotic premise.
    xs = [4**(3*i) for i in range(k+1)]
    ys = [F(j,k) for j in range(k+1)]
    precision = 10**70

    def floor_root(x):
        return F(isqrt(precision**2*x.numerator//x.denominator), precision)

    def mixed(x, y):
        return (floor_root(x+y)-floor_root(x+ys[0])
                -floor_root(xs[0]+y)+floor_root(xs[0]+ys[0]))

    err = F(4, precision)
    lower = F(0)
    for perm in permutations(range(k)):
        parity = sum(perm[i]>perm[j] for i in range(k) for j in range(i+1,k))
        sign = (-1)**parity
        terms = [-mixed(xs[i+1],ys[perm[i]+1]) for i in range(k)]
        if min(terms) <= err:
            raise AssertionError("interval crossed zero")
        lower += sign*prod(x-sign*err for x in terms)
    return lower


def replay():
    for path, pin in PINS.items():
        if digest(ROOT/path) != pin:
            raise ValueError(f"Source mismatch: {path}")
    checks = {}

    def check(name, ok):
        if not bool(ok):
            raise AssertionError(name)
        checks[name] = True

    check("parent", prior() == json.loads(
        (ROOT/"claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch016.json").read_text(encoding="utf-8")))
    a,b,c,g,u,v,t,r,d,w,z = s.symbols("a b c g u v t r d w z", real=True)
    P = lambda x: x*x-g*x
    E = P(a)+P(b)-P(c)
    for x, rest in [(c,P(a)+P(b)-E),(a,P(c)-P(b)+E),(b,P(c)-P(a)+E)]:
        check("completion_"+str(x), s.expand((x-g/2)**2-rest-g*g/4) == 0)
    root = s.sqrt(1-u*u*v)
    check("kernel_derivative", s.simplify(2*s.diff(root/u,u,v)*root**3+1) == 0)
    # Line test: z base square, r base dot direction, w squared step,
    # d constant square displacement and b the linear displacement slope.
    base = z+2*r*t+w*t**2
    line = s.Poly(s.expand(P(base+d+b*t)-P(base)), t)
    check("line_cubic", s.expand(line.nth(3)-2*b*w) == 0)
    check("line_quadratic", line.nth(2).subs(b,0) == 2*d*w)
    check("fixed_output_quartic", s.Poly(P(base)+P(base+d+b*t), t).nth(4) == 2*w**2)
    xyz = s.Matrix(4,3,lambda i,j: 1/(1+s.Rational(i+j+1,5)))
    yy = s.Matrix(4,3,lambda i,j: (i+1)**j)
    check("rank_test_oracle", (xyz*yy.T).rank() == 3)
    rows = []
    orders = (2,3,4)  # mixed orders of the rank argument
    for k in orders:
        check(f"positive_minor_oracle_{k}", interval_minor(k)>0)
        for q in range(k):
            m = k-1-q
            p = m*(m+1)//2
            hp = m-q-F(2*p,k)
            up = F(m*(m-1),2)+q-F((k-2)*p,k)
            dp = q+p*(F(1,k)-F(1,2))
            worst = F(3,4)*hp+F(5,12)*max(dp,0)
            check(f"scale_{k}_{q}", -hp == up == F(q*(q+1),k))
            check(f"decay_{k}_{q}", worst<0 if q else (hp==0 and dp<=0 and p>0))
            rows.append(dict(order=k,errors=q,H=str(hp),U=str(up),D=str(dp),C=str(worst)))
    loss = sum(F(1,4) for _ in orders)+F(1,2)
    cost = loss/2-1
    check("weighted_series", loss==F(5,4) and cost==F(-3,8) and cost<0)
    return dict(id="R-586",source_sha256=PINS,verifier_sha256=digest(Path(__file__)),
                checks=checks,rank_table=rows,biclique_power=str(loss),integrated_power=str(cost),
                scope="Exact identities and finite stress tests only; see proof for uniform estimates.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/ExchangeIncidence.lean"
    r = harness.run(cache,Path.home()/".elan")
    keep = ("compiler_version","toolchain","source_sha256","package_revisions","declarations","exit_code")
    return {key:r[key] for key in keep}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache",type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    report = replay()
    if args.write_run:
        if args.lean_cache is None:
            p.error("A fresh Lean run is required at issuance")
        report["partial_lean"] = kernel(args.lean_cache.resolve())
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(report, indent=2)+"\n")
    else:
        issued = json.loads(RUN.read_text(encoding="utf-8"))
        lean = issued.pop("partial_lean")
        if report != issued:
            raise ValueError("Changed algebra run")
        if args.lean_cache and lean != kernel(args.lean_cache.resolve()):
            raise ValueError("Changed Lean replay")
    print(f"EXCH016 ENDPOINT: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

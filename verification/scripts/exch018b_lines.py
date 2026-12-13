"""R-588: algebra and rational power audits; not a proof of the incidence or PDE steps."""

import argparse
from fractions import Fraction as F
from itertools import combinations
import json
from pathlib import Path

import sympy as s

from exch018_joint import PINS as PARENT, RUN as OLD_RUN, digest, replay as prior
import pah_v2_gd001_lean as harness


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch018b.json"
PINS = {
    **PARENT,
    "verification/scripts/exch018_joint.py":
        "1a8e034a247f7d81de115f3f82b4111ff84e12e796421c57e49e0aa8332b7361",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch018.json":
        "e5b7dfd27390a64decb047b22a287bfd8e1531f5c4cd4818461bb3e447d9c8f5",
    "strategy/physical-candidates/TECT-EXCH-018-joint-v1.json":
        "30fefc70a4c46028ddf0f6d51f1cf187aaa3ac31b14180849b7ce82f073404ad",
    "strategy/physical-candidates/TECT-EXCH-018-compact-proof-v1.md":
        "2fc0525db25e735ad09cba5c74c04efbb3fc6f2a902e689caf91f76b87890557",
    "claims/C6-SPACETIME-SIGNATURE/notes/joint-mask-261213-v1.0.tex.txt":
        "a23f897bd7d486955784aef0a2e0796fcd2675f5619bb839fa86f14205d02495",
    "claims/C6-SPACETIME-SIGNATURE/notes/joint-mask-261213-v1.0.pdf":
        "4d7218dfcf2b83ecf4f6b8b8ffe5b1a985f3fa31f649ce8bcaf4d871c85671f9",
    "verification/lean/Tect/ExchangeLines.lean":
        "469b85b3f537a42651f6411429d64ee8990bc16be59c5736ca7c91d86a8f8a6f",
}


def powers():
    # Log_N of the quantities in sections 6-7. Each tested expression is a
    # maximum of affine functions, so vertices give exact upper bounds.
    nu = F(1, 2000)
    switch = F(3, 20)
    out = {}

    def keep(label, power):
        out[label] = max(power, out.get(label, power))

    for v in (F(1,24), switch, F(1,4)):
        cap = -F(1,18)+4*v/3
        tau = -F(7,12)+2*v
        upper = nu-v
        for length in (F(0), cap):
            error = max(4*upper, 2*tau-2*length)
            width = max(upper, error)
            normal = 2*nu + 2*length + error/2
            keep("cap_det", 3*nu+3*length-3*v+max(3*width, error+width))
            if v <= switch:
                keep("impossible_normal", normal)
            if v >= switch:
                keep("angle", max(error/2, 2*nu+2*length+error))
                keep("orthogonality", normal+cap-3*v)
        if v >= switch:
            cost = max(-4*v+3*cap, -2*v+2*cap+tau,
                       -v+cap+2*tau, -v+2*cap+4*tau)
            keep("normal_before_slack", cost)
            keep("normal_after_slack", cost+7*nu)
            angle = max(-2*v, tau, 2*cap-4*v, 2*tau)
            spread = max(cap+1-4*v+max(-2*v+angle, -4*v), 1-4*v+2*tau)
            keep("integer_before_slack", spread)
            keep("integer_after_slack", spread+12*nu)
    return out


def replay():
    for path, expected in PINS.items():
        if digest(ROOT/path) != expected:
            raise ValueError("Changed input: "+path)
    checks = {}

    def check(label, ok):
        if not bool(ok):
            raise AssertionError(label)
        checks[label] = True

    check("compact_and_ancestors", prior() == json.loads(OLD_RUN.read_text(encoding="utf-8")))
    x,y,t,c,d,g,k,h,z = s.symbols("x y t c d g k h z")
    P = lambda w: w**2-z*w
    b = c-d
    poly = s.Poly(P(b+2*k*t+h*t*t)-P(c+2*(k+g)*t+h*t*t), t)
    first, second, third = [poly.nth(i) for i in range(1,4)]
    check("line_cubic", poly.degree()==3 and third==-4*g*h)
    check("line_quadratic", second==-2*d*h-8*g*k-4*g**2)
    check("line_first", s.expand(first+4*(d*k+g*(c-z/2)))==0)
    check("elimination", s.expand(d*second-2*g*first+
          2*(d*d*h-(4*c-2*z-2*d)*g*g))==0)
    check("phase_spacing", s.expand(P(c)-P(b)-d*(b+c-z))==0)
    for ix, (yc,yk) in enumerate(((b,k),(c,k+g))):
        check("pivot_role_"+str(ix), s.expand(first+4*(
              d*(yk+(-1)**ix*g)+g*(yc-z/2)))==0)
    # Test oracle including uneven nodes; the all-gap argument is in section 4.
    for nodes in combinations((-91,-7,-4,-1,0,1,2,3,43,116),4):
        den = {a:s.prod(a-bv for bv in nodes if bv!=a) for a in nodes}
        pivot = min(nodes, key=lambda a:abs(den[a]))
        for a in nodes:
            co = [F(1,den[a])]
            for bv in nodes:
                if bv!=a:
                    co = [i*(pivot-bv)+j for i,j in zip(co+[0],[0]+co)]
            if max(map(abs,co))>3 or abs(co[-1])>1:
                raise AssertionError((nodes,a))
    check("sample_interpolation", len(nodes)==4)
    # Derived powers of p,q in the two balanced marked-incidence costs.
    for a1,a2 in ((F(3,8),-F(1,8)),):
        check("partition_balance", (1-2*a1/3, F(2,3)-2*a2/3)==
              (2*a1,1+2*a2)==(F(3,4),)*2)
    powers_found = powers()
    for name, val in powers_found.items():
        check(name, val<0)
    check("normal_margin", powers_found["normal_before_slack"]<=-F(1,36))
    check("spread_margin", powers_found["integer_before_slack"]<=-F(7,180))
    u,v,r,theta,ell,eps = s.symbols("u v r theta ell eps")
    kernel0 = s.sqrt(x*x+y*y-1)
    mixed = s.Matrix(3,3,lambda i,j:
                     s.diff(kernel0,x,i+1,y,j+1).subs({x:1,y:1}))
    check("missing_jet", mixed.det()==-720)
    normal = mixed[:2,:2]/2-s.Matrix([s.Rational(1,2),-u])*s.Matrix([[s.Rational(1,2),-v]])
    constraints = [normal.det(), (u-s.Rational(1,4))*(v-s.Rational(1,4))-s.Rational(9,16)]
    total, prod = s.symbols("total prod")
    syms = [s.symmetrize(p,u,v,formal=True) for p in constraints]
    equations = [p.subs({pairs[0][0]:total,pairs[1][0]:prod}) for p,rem,pairs in syms if rem==0]
    solution = s.solve(equations,[total,prod],dict=True)[0]
    check("normal_limits", solution=={total:8,prod:s.Rational(5,2)})
    quad = (u*u-total*u+prod).subs(solution)
    check("planar_contradiction", s.degree(s.gcd(quad,2*u**2+2*u-1),u)==0)
    for kap in (F(0), F(1,3)):
        loss = F(5,12)*(1+kap)
        check("missing_noise_"+str(kap), (2-loss)/3 > F(1,2)-kap/6 and
              2-loss>F(4,3) and loss<F(2,3))
    # Direct expansion of the inverse quartic at a positive high square.
    derivs = [s.diff(s.sqrt(1+t),t,i).subs(t,0)*2**(2*i-1)/s.factorial(i)
              for i in range(1,4)]
    check("high_expansion", derivs==[1,-1,2])
    leading_e = -eps/(4*(1+z))
    leading_f = -eps*(1+theta/2)/(2*(1+z))
    check("shear", s.factor(leading_f-(1-ell)*leading_e/2+
          eps*(3+2*theta+ell)/(8*(1+z)))==0)
    check("convex_row_wedge", s.Matrix([[1,3+2*theta],[u,2+u]]).det().expand()==
          2-2*u-2*u*theta)
    check("column_wedge", s.Matrix([[1,1],[-v,-1]]).det()==v-1)
    for side, exps in (("row",[1,2,4,6]),("column",[0,-1,-3,-5])):
        wronskian = s.Matrix(4,4,lambda i,j:s.diff(x**exps[j],x,i).subs(x,1))
        check("confluent_"+side, wronskian.det()!=0)
    noise = 2-F(5,12)
    pmin = noise/3
    check("mixed_minor_noise", max(3-6*pmin,3-noise-3*pmin,
          3-2*noise-pmin,3-3*noise)<0)
    # Vertices and pairwise crossings of the two concave piecewise linear bounds.
    low = lambda a: 1+2*(1-a)/3
    common = lambda a: F(4,3)+a
    high = lambda a: 2-2*a
    for label, fun in (("low",low),("high",high)):
        gap = lambda a: fun(a)-common(a)
        cross = gap(F(0))/(gap(F(0))-gap(F(1)))
        worst = max(min(common(a),fun(a)) for a in (F(0),cross,F(1,4)))
        check(label+"_plane_noise", 0<=cross<=F(1,4) and worst<noise)
    coeff = s.Matrix(2,3,lambda i,j:s.diff((1+x)**(-1-2*i),x,j+1).subs(x,0))
    weights = coeff[:,:2].inv()*coeff[:,2]
    check("third_chord", list(weights)==[-8,-7])
    for val in (s.S.One,s.Rational(1,4)):
        check("low_norm_"+str(val), -val/2+2*val*(val-s.Rational(1,4))!=0)
        check("high_norm_"+str(val), (weights[0]/2-weights[1]*val)+3*(-2*val**2)!=0)
    return dict(id="R-588", source_sha256=PINS, verifier_sha256=digest(Path(__file__)),
                checks=checks, powers={k:str(v) for k,v in powers_found.items()},
                scope="Partial exact algebra and power checks only; no PDE or incidence formalization.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/ExchangeLines.lean"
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
    print(f"EXCH018B: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

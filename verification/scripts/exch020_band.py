"""EXCH-020: coefficient, phase, lattice and exponent checks; not an absorption proof."""

import argparse
from fractions import Fraction as F
from itertools import product
import json
from math import gcd
from pathlib import Path

import sympy as s

from exch019_residual import PINS as PARENT, RUN as OLD_RUN, digest, harness, replay as prior


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch020.json"
PINS = {
    **PARENT,
    "verification/scripts/exch019_residual.py":
        "d27bdea55c2c67bdaff62fbf71195e143a99d29857ce624d9ea522304c9ea31c",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch019.json":
        "14337860a422c4d8747d454b50f73b4a9f6524b749acb7fc9ecfabe58e0ee3d6",
    "strategy/physical-candidates/TECT-EXCH-019-result-v1.json":
        "89fa3085bb9da1a864c7503293a1cfe4bdc55056aea6aa14e2e811e7c5314dab",
    "claims/C6-SPACETIME-SIGNATURE/notes/one-carrier-261213-v1.0.tex.txt":
        "f0685adbcb545f461e3ac18d850e280e1f425d094ce80ae51e35bbcd6c46b914",
    "claims/C6-SPACETIME-SIGNATURE/notes/one-carrier-261213-v1.0.pdf":
        "7b4938747e8cd18125c31e19b4b8926ac9af994c3c9a4021735ffc515050d668",
    "verification/lean/Tect/ExchangeBand.lean":
        "f788f3e1aa3dd0396812d87f404e9f059d0532a8a868290a3e0e4a28ff7bc0e1",
}


def lattice(check):
    """Finite stress of the oriented charge, not the uniform lemma."""
    # Small tangent square above a distant pole, and a repeated corner.
    pole = 2048
    points = list(product(range(-4,5),range(-4,5),[pole]))
    dot = lambda x,y: sum(a*b for a,b in zip(x,y))
    sub = lambda x,y: tuple(a-b for a,b in zip(x,y))
    sq = lambda x: dot(x,x)
    points = [p for p in points if sq(p)==pole**2+5]
    primitive = lambda x: tuple(t//gcd(*x) for t in x)
    multiplicity = {}
    zero = 0
    for p,x,y in product(points,repeat=3):
        h,d = sub(x,p),sub(y,p)
        z = tuple(a+b for a,b in zip(x,d))
        if z not in points:
            continue
        if not sq(h) or not sq(d):
            zero += 1
            continue
        if dot(h,d) or 2*dot(p,d)!=-sq(d):
            raise AssertionError("not orthogonal")
        if sq(primitive(h)) < sq(primitive(d)):
            continue
        multiplicity.setdefault((p,h),set()).add(d)
        opposite = tuple(-t for t in d)
        multiplicity.setdefault((y,h),set()).add(opposite)
    check("cap_has_rectangles",bool(multiplicity))
    check("oriented_edge_and_reverse",max(map(len,multiplicity.values()))==1)
    check("zero_edge_inclusion_exclusion",zero==2*len(points)**2-len(points))
    check("primitive_reduction_exercised",any(gcd(*h)>1 for p,h in multiplicity))
    return len(multiplicity)


def replay():
    for path, expected in PINS.items():
        if digest(ROOT/path)!=expected:
            raise ValueError("Changed source: "+path)
    checks = {}

    def check(label, valid):
        if not bool(valid):
            raise AssertionError(label)
        checks[label] = True

    parent = json.loads(OLD_RUN.read_text(encoding="utf-8"))
    parent.pop("partial_lean")
    check("R589_replay",parent==prior())
    params = json.loads((ROOT/next(p for p in PINS if
        p.endswith("/production_functional_manifest.json"))).read_text(encoding="utf-8"))["parameters"]
    Y,Z,dr = (s.Rational(str(params[key])) for key in ("Y","Z","rho_regularizer"))
    check("elliptic_and_smooth",Y>0 and dr>0)
    t,j,k,l,q,h,A,B,C = s.symbols("t j k l q h A B C",real=True)
    om = lambda a:Y*h**4*a**2+Z*h**2*a
    check("radial_spacing",s.expand(om(C)-om(B)-(C-B)*(Y*h**4*(C+B)+Z*h**2))==0)
    x = s.Symbol("x",real=True)
    wave = lambda m,a:s.exp(s.I*(h*m*x-om(a)*t))
    high = wave(j+k-q,C)
    pair = (wave(j,A)*wave(k,B)).conjugate()*s.exp(s.I*h*q*x)
    mixed = pair*high
    other = pair*wave(q-j-k,C).conjugate()
    for label,v,sign in (("mixed",mixed,-1),("all_plus",other,1)):
        check(label+"_momentum",s.simplify(v.diff(x))==0)
        check(label+"_phase",s.simplify(v.diff(t)/v-s.I*(om(A)+om(B)+sign*om(C)))==0)
    check("jet_sign",s.simplify(high.diff(x)*wave(k,B).conjugate().diff(x)/
          (high*wave(k,B).conjugate())-h**2*k*(j+k-q))==0)
    f = s.Function("f")(t)
    check("actual_force_rotation",s.simplify((s.exp(s.I*om(A)*t)*f).diff(t)
        +s.I*s.exp(s.I*om(A)*t)*(s.I*f.diff(t)-om(A)*f))==0)
    # Finite Taylor test of the original regularized reciprocal on a complex line.
    order = 19
    z = 1+2*s.I+t*(2-3*s.I)
    den = s.expand(z*z.conjugate())+dr
    co = s.Poly(den,t)
    seq = [1/co.nth(0)]
    for i in range(1,order+1):
        seq.append(-sum(co.nth(u)*seq[i-u] for u in range(1,min(i,2)+1))/co.nth(0))
    inv = s.Poly(sum(value*t**i for i,value in enumerate(seq)),t)
    check("reciprocal_jet",all((co*inv).nth(i)==int(i==0) for i in range(order+1)))
    check("not_a_polynomial_replacement",(co*inv).nth(order+1)!=0)
    check("low_quartic_dominance",(order+2)<32**4)
    check("extreme_momentum_separation",F(4,128)+F(order+1,64)<1)
    edges = lattice(check)
    H,eps = F(2,5),F(1,1000)
    check("smooth_tail",F(7,2)-H*(order+1)/2==F(-1,2))
    check("slow_time",4*H<2)
    check("large_low_tail",2-F(1,2)-F(9,2)+4*H<0)
    check("force_placement",2-4+F(3,2)<0)
    dim = 4
    p = F(2*(dim+1),dim-1)
    inv_small = 1-2/p
    check("interpolated_holder",inv_small==(F(1,2)+1/p)/2)
    check("four_wave_holder",2/p+2*F(1,5)==1)
    bern = 3*(F(1,2)-inv_small)
    check("bernstein_vs_localization",bern==1/p)
    alpha = bern/2+3*eps
    gain = (F(7,3)-2)/2
    theta = gain/2
    power = F(1,2)+(1-theta)/2
    powers = {"large":2-4+2*eps+6*(F(1,2)-F(1,5)),
              "second_high":alpha-H/2,"low_gradient":alpha+H-1,
              "modulation":alpha-gain,"small_derivative":3*eps+(bern-1)*(1-F(7,8)),
              "interpolated":alpha-2*theta}
    check("summable_margins",all(v<0 for v in powers.values()))
    check("interpolation_regression",powers["interpolated"]==F(-41,3000))
    check("distance_loss",power==F(23,24) and power<1)
    return dict(id="R-590",source_sha256=PINS,verifier_sha256=digest(Path(__file__)),
                checks=checks,finite_oriented_edges=edges,
                powers={k:str(v) for k,v in dict(powers,alpha=alpha,distance=power).items()},
                scope="Partial checks only. Uniform signed absorption and uniqueness open.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/ExchangeBand.lean"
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
    print(f"EXCH020: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

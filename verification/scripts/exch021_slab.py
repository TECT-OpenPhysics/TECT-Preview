"""EXCH-021: exact shifted-slab checks. No full uniform or uniqueness verdict."""

import argparse
from fractions import Fraction as F
import json
from math import isqrt
from pathlib import Path

import sympy as s

from exch020_band import PINS as PARENT, RUN as OLD_RUN, digest, harness, replay as prior


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch021.json"
PINS = {
    **PARENT,
    "verification/scripts/exch020_band.py":
        "e40370e0226837cbb8bacda0b7b58b6a027fe2a8bc7ca742b6ad497deddc632f",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch020.json":
        "ae76c1d408e1abf2afff23b34bf641cd4e77905717236d7ffee5d5be706ff770",
    "strategy/physical-candidates/TECT-EXCH-020-result-v1.json":
        "40a9849e4c739b6ed8f80627243def8e4c7d03860a9c742e3018b08c6c9c16a7",
    "verification/lean/Tect/ExchangeSlab.lean":
        "99baa7dfb319b264d6cc78c25c37d9fb5e93e6d110ba70d90c5e331d9aead0ab",
    "claims/C6-SPACETIME-SIGNATURE/notes/shifted-slab-261213-v1.0.tex.txt":
        "025711a3e76fec859c6dbbe856c13c233ab4ae0d69f858fe147e345db550a919",
    "claims/C6-SPACETIME-SIGNATURE/notes/shifted-slab-261213-v1.0.pdf":
        "dbfdf0334e52c3958f3bde3fc99a44e14d2aa3faaf08a0f4b4200f5ab1f7b44a",
}


def powers(check):
    # Chosen proof parameters (not physical constants).
    m, large, short = F(51,100), F(489,1000), F(6,100)
    U = 4*m-2
    B = m+(2*m-1)+(3*m-1)+U
    L = (B-2*large)/2
    H = large-L
    nodes = m-H
    alpha = 2*H-1
    beta = U+nodes-alpha
    axis = max(beta-H,U+3*nodes-1-H,m-1)
    margins = {
        "shifted_bin": F(1,3)+U-2, "shifted_length": F(1,3)-1,
        "short_separation": U-short, "short_cross": 2*short+max(m-1,short-F(1,2)),
        "small_primitive": large+m-1, "line_cross": U+2*m-1-large,
        "two_minors": B-3*large, "quadratic": U+2*nodes-2*H,
        "axis_cross": 2*L+axis,
    }
    for name,value in margins.items():
        check(name,value<0)
    check("budget",U>0 and B==10*m-4 and nodes>0 and L>0)
    check("witness",L==F(61,1000) and axis==F(-162,1000))
    slope = 3*(F(1,2)-F(2,5))
    cut = (slope+F(3,2))/(2+slope)
    loss = slope*(1-cut)
    check("balanced",cut==F(18,23) and 2*cut-F(3,2)==loss==F(3,46))
    check("not_uniform",0<loss<slope/2)
    return {k:str(v) for k,v in dict(margins,cap=m,cut=cut,loss=loss).items()}

def matching(check, params, side):
    # Many k on a single pair of spheres, all matched to a single j.
    Y,Z = [F(str(params[k])) for k in ("Y","Z")]
    examples = []
    for r in (3,6,12,24):  # test inputs
        radius = 5**r
        N = 1 << (radius.bit_length()-1)
        u = (isqrt(9*N-1)+4)//4
        a = 4*u*u
        b = radius**2+u*u
        check(f"radii_{r}",N<a<=b and N*N<=b<4*N*N)
        pts = set()
        for k in range(2*r+1):
            x,y = 1,0
            for t in range(2*r):
                sign = 1 if t<k else -1
                x,y = 2*x-sign*y,2*y+sign*x
            pts.add((x,y))
        count = len(pts)
        check(f"norm_{r}",count==2*r+1 and all(x*x+y*y==radius**2 for x,y in pts))
        upper = (2*F(22,7)/side)**2*a
        check(f"slab_{r}",abs(Y)*upper**2+abs(Z)*upper<N**2)
        # Unnormalized sum = count, product of squared l2 norms = count^2.
        edges = {(-u,x,y):(u,x,y) for x,y in pts}
        images = set(edges.values())
        val = sum((x+2*u,y,z) in images for x,y,z in edges)
        check(f"ratio_{r}",val**2==len(edges)*len(images))
        examples.append(dict(r=r,N=N,representations=count))
    return examples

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
    check("R590_replay",parent==prior())

    def source(suffix):
        return json.loads((ROOT/next(p for p in PINS if p.endswith(suffix))).read_text(encoding="utf-8"))

    params = source("/production_functional_manifest.json")["parameters"]
    space = source("/TECT-EXCH-001-contract-v1.json")["scope"]["space"]
    side = int(space.split("side-")[1].split()[0])
    h = 2*s.pi/side
    Y,Z = [s.Rational(str(params[key])) for key in ("Y","Z")]
    b,d,p,a,t,n,H,x,y = s.symbols("b d p a t n H x y")
    P = Y*h**4*b**2+Z*h**2*b
    check("exact_shift",s.expand(P.subs(b,b+d)-P-d*P.diff(b)-Y*h**4*d**2)==0)
    check("other_endpoint",s.expand(P-P.subs(b,b-d)-d*P.diff(b)+Y*h**4*d**2)==0)
    delta = (p+a)**2-p**2
    check("orthogonality",s.expand(delta.subs(p,p+t)-delta-2*t*a)==0)
    z = a*n**2+b*n
    poly = s.Poly(z**2+(n*H)**2+2*x*z+2*y*n*H,n)
    check("interpolation",poly.all_coeffs()==[a**2,2*a*b,b**2+H**2+2*a*x,2*H*y+2*b*x,0])
    # Conic regression: both the linear and n^2 coefficients must be present.
    rows = []
    for n0 in (-4,-1,0,2,7):
        p0 = 3*n0**2-5*n0
        rows.append([1,p0,n0,p0**2,p0*n0,n0**2])
    mat = s.Matrix(rows)
    minors = [
        mat[:,[c for c in range(6) if c!=i]].det() for i in range(6)]
    check("quadratics",minors[3]==minors[4]==0 and minors[1]*minors[5]!=0)
    check("minor_sign",minors[5]==-3*minors[1])
    limits = powers(check)
    cases = matching(check,params,side)
    return dict(id="R-591",source_sha256=PINS,verifier_sha256=digest(Path(__file__)),
                checks=checks,powers=limits,matching=cases,
                scope="Partial algebra and matching only. Full shifted bound and uniqueness open.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/ExchangeSlab.lean"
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
    print(f"EXCH021: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

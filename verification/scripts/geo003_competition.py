"""GEO003: interval Taylor jet of the exact EXCH field and a matched linear control."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from math import factorial
from pathlib import Path

import numpy as np

from geo002_growth import I, det, digest, harness
import geo003_independent as independent


ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-003-contract-v1.json"
PIN = "f3ebf74713d33ef600e77ade0e63f0694612e355e2543ef5591ed679ec908d5f"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo003.json"


def isolate(f, left, right, steps):
    # Keep enclosing endpoints even if the sign at a midpoint is undecidable.
    lo,hi = F(left),F(right)
    s0 = f(I(lo)).sign()
    assert s0 == -f(I(hi)).sign()
    for _ in range(steps):
        mid = (lo+hi)/2
        y = f(I(mid))
        if y.l <= 0 <= y.h:
            break
        if y.sign()==s0:
            lo = mid
        else:
            hi = mid
    return I(lo,hi)


def axis(n):
    return np.array([[I(int(i==j)) for j in range(n)] for i in range(n)])


def column(A,j):
    # Adjugate column, not an inverse at a singular endpoint.
    return np.array([(-1)**(i+j)*det(np.delete(np.delete(A,j,axis=0),i,axis=1))
                     for i in range(len(A))])


def solve(A,b):
    d = det(A)
    ans = []
    for j in range(len(A)):
        C = A.copy()
        C[:,j] = b
        ans.append(det(C)/d)
    return np.array(ans)


def exp_step(A,rate):
    # log 2 = 2 atanh(1/3); bound the tail by the geometric series.
    terms = 45
    lo = 2*sum(F(1,(2*i+1)*3**(2*i+1)) for i in range(terms))
    log2 = I(lo,lo+F(9,4*3**(2*terms+1)))
    scale,degree = 6,42
    B = A*(log2/(rate*2**scale))
    assert max(sum(max(abs(x.l),abs(x.h)) for x in row) for row in B) < 1
    E = axis(len(A))
    exp = E.copy()
    for j in range(degree,0,-1):
        exp = E+(exp@B)*I(F(1,j))
    rem = F(2,factorial(degree+1))
    exp = exp + I(-rem,rem)
    for _ in range(scale):
        exp = exp@exp
    return exp


def model(P, parent, check):
    val = lambda name: F(str(P[name]))
    e = F(parent["model"]["inserted_parameters"]["epsilon"])
    R,l,g,lock = map(val,("r","lambda","gamma","k_lock"))
    S = -3*l/(4*g)
    E = axis(3)
    diag = np.array([F(str(x))+lock for x in P["family_masses"]],dtype=object)
    M = np.diag(diag)-lock/3
    m = isolate(lambda t: det(M-E*t), ".02811617233511",".02811617233512",92)
    u = np.array([I(1)/(x-m) for x in diag])
    u = u/(u@u).sqrt()

    def mu(r):
        p = S-2*r*r
        return R+m+l*p+g*p**2-2*e*r
    r = isolate(lambda b:(1+b*b-2*mu(b))*b-e*(S-2*b*b),
                ".1175720768512",".1175720768514",85)
    p = S-2*r*r
    U = u*p.sqrt()
    w = mu(r)
    def atan(q,n):
        return sum(F((-1)**j,(2*j+1)*q**(2*j+1)) for j in range(n))
    pi = 16*I(atan(5,30),atan(5,31))-4*I(atan(239,10),atan(239,11))
    k = 2*(pi*2/val("Lx"))**2
    d = k*(val("Z")+val("Y")*k)
    floor = val("rho_regularizer")
    den = val("M_X")**2+val("classii_mass_regularizer")
    alpha,beta = val("alpha_X"),val("beta_X")
    a,b,c = val("cJJ")*alpha**2/den,val("cJK")*alpha*beta/den,val("cKK")*beta**2/den
    anchor = np.array([*U,r,I(0),I(0),I(0),I(0)])
    F8 = axis(8)
    rho = sum(2*np.outer(F8[i],F8[i]) for i in (0,1,2,4,5,6))
    L = rho@anchor

    def cross(i,j):
        return np.outer(F8[i],F8[j])+np.outer(F8[j],F8[i])

    forms = [2*(cross(0,1)+cross(4,5)),2*(cross(0,5)-cross(1,4)),
             cross(0,0)-cross(1,1)+cross(4,4)-cross(5,5)]
    G = F8*0
    rows = []
    for D in forms:
        J = D@anchor
        q = (anchor@J)/(2*(p+floor))
        K = J-L*q
        G += np.outer(J,J)*a+(np.outer(J,K)+np.outer(K,J))*b+np.outer(K,K)*c
        rows.append((D,J,K,q))
    check("no_cross",all(z.l==z.h==0 for z in G[:4,4:].flat))
    X,Y = G[:4,:4]*k,G[4:,4:]*k
    core = M+E*(d-m)
    X[:3,:3] += core+np.outer(U,U)*(2*(l+2*g*p))
    Y[:3,:3] += core+E*(4*e*r)
    for H in (X,Y):
        H[:3,3]=H[3,:3]=U*(-2*e)
    X[3,3],Y[3,3] = 1+3*r*r-2*w,1+r*r-2*w
    T = Y@X
    E4 = axis(4)
    rate2 = isolate(lambda v: det(T+E4*v),".000200",".000201",67)
    rate = rate2.sqrt()
    xx = column(T+E4*rate2,2)
    xx = xx/(L[:4]@xx)
    yy = -(X@xx)/rate
    W = np.concatenate((xx,yy))
    check("visible", (L@W).l>F(".99999") and (L@W).h<F("1.00001"))
    def differential(v):
        A = F8*0
        for D,J,K,q in rows:
            j = D@v
            z = j-(rho@v)*q-L*((K@v)/(p+floor))
            half = np.outer(j,J)*a+(np.outer(j,K)+np.outer(z,J))*b+np.outer(z,K)*c
            A += half+half.T
        return A
    grad = np.array([W@differential(v)@W for v in F8])
    cur = (differential(W)@W)*(k/2)+grad*(k/4)
    x,B,y,C = xx[:3],xx[3],yy[:3],yy[3]
    read = x@x+y@y
    lin = L@W
    slope = l+2*g*p
    real = U*(slope*read+g*lin**2)+x*(slope*lin)-(x*B+y*C)*(2*e)
    imag = y*(slope*lin)+(y*B-x*C)*(2*e)
    local = np.array([*real,r*(3*B*B+C*C)-e*(x@x-y@y),*imag,2*r*B*C-2*e*(x@y)])
    R2 = cur+local
    # (2g I - A) Z = J R2. Schur complement in the real coordinates.
    zx = solve(T+E4*(4*rate2),R2[4:]*(2*rate)-Y@R2[:4])
    zy = (-R2[:4]-X@zx)/(2*rate)
    Z2 = np.concatenate((zx,zy))
    A = np.block([[E4*0,Y],[-X,E4*0]])
    step = exp_step(A,rate)
    check("doubling", all(z.l<=0<=z.h for z in step@W-W*2))
    field = L@Z2
    observed = field+read
    linear = read+(L@((step-F8*2)@Z2))/2
    driven = observed-linear
    left = np.concatenate((yy,xx))/(2*(xx@yy))
    spectral = left@Z2
    check("left", ((left@np.concatenate((R2[4:],-R2[:4])))-rate*spectral).l<=0
          <=((left@np.concatenate((R2[4:],-R2[:4])))-rate*spectral).h)
    return dict(rate=rate,square=read,field=field,observed=observed,linear=linear,
                driven=driven,spectral=spectral)

def replay():
    checks = {}
    def check(label, ok):
        if not bool(ok):
            raise AssertionError(label)
        checks[label] = True

    def read(path):
        return json.loads((ROOT/path).read_text(encoding="utf8"))
    check("contract",digest(ROOT/CONTRACT)==PIN)
    pins = read(CONTRACT)["source_sha256"]
    for path,sha in pins.items():
        check("hash:"+path,digest(ROOT/path)==sha)
    def source(suffix):
        return read(next(p for p in pins if p.endswith(suffix)))
    P = source("/production_functional_manifest.json")["parameters"]
    theory = source("/TECT-EXCH-001-contract-v1.json")
    coeff = model(P,theory,check)
    # Test oracles, never used to derive any field or comparison.
    boxes = dict(square=(391813,391814),field=(89455,89456),observed=(481269,481270),
                 linear=(320438,320439),driven=(160831,160832),spectral=(3,4))
    for name,(a,b) in boxes.items():
        check("enclosure:"+name, a<coeff[name].l<=coeff[name].h<b)
    numeric = independent.audit(P,theory)
    for name,w in coeff.items():
        q = F(numeric[name])
        check("independent:"+name,max(abs(w.l-q),abs(w.h-q))<F(1,10**9))
    check("readout_alone_misleads",coeff["square"].l>coeff["driven"].h>0)
    check("same_seed_control",coeff["observed"].l>coeff["linear"].h>0)
    check("not_pure_observation",coeff["field"].l>0 and coeff["spectral"].l>0)

    # Exact real-shell multiplication and independent tangent Hessian check.
    import sympy as s
    vertices = [v for v in product((-1,1),repeat=3) if v[0]*v[1]*v[2]==1]
    modes = {tuple((x-y)//2 for x,y in zip(v,w)):(i,j)
             for i,v in enumerate(vertices) for j,w in enumerate(vertices) if i!=j}
    check("tetrahedral_star", set(modes)=={n for n in product((-1,0,1),repeat=3)
                                          if sum(z*z for z in n)==2})
    star = list(modes)
    def plus(p,q):
        return tuple(a+b for a,b in zip(p,q))
    for n,(i,j) in modes.items():
        pairs = [(modes[p],modes[q]) for p in star for q in star if plus(p,q)==n]
        paths = [((i,k),(k,j)) for k in range(4) if k not in (i,j)]
        check("convolution:"+str(n),sorted(pairs)==sorted(paths+[(q,p) for p,q in paths]))
    # Fourier matrix for sqrt(12) times DG on the projected tangent.
    adjacency = s.Matrix([[int(tuple(a-b for a,b in zip(x,y)) in modes)
                           for y in star] for x in star])
    d = len(star)
    project = s.eye(d)-s.ones(d)/d
    op = project*(2*adjacency-4*s.eye(d))*project
    check("normal_shape_spectrum", op.eigenvals()=={-8:5,-4:3,0:4})
    check("translation_null", op*s.Matrix(star)==s.zeros(d,3) and s.Matrix(star).rank()==3)
    seed = [(1,1,0),(-1,-1,0),(-1,0,1),(1,0,-1)]
    triad = {n:sum((F(1,4) for p in seed for q in seed if plus(p,q)==n),F(0)) for n in star}
    check("absent_third_mode", {k:v for k,v in triad.items() if v}==
          {(0,1,1):F(1,2),(0,-1,-1):F(1,2)})
    check("maximum_location",sum(plus(p,q) in modes for p in star for q in star)==48)
    check("stripe",not any(plus(p,q) in modes for p in seed[:2] for q in seed[:2]))
    return dict(id="R-594",source_sha256=pins,contract_sha256=PIN,
                verifier_sha256=digest(Path(__file__)),secondary_sha256=digest(Path(independent.__file__)),
                checks=checks,enclosures={k:v.bounds() for k,v in coeff.items()},independent=numeric,
                scope="Local real-star contrast and shape jet checks; analytic proof in the note.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryCompetition.lean"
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
    print(f"GEO003: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

"""GEO005: certified periodic density peak and cell geometry checks."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from itertools import combinations
from pathlib import Path

import numpy as np

from geo002_growth import I, digest, harness
from geo004_robustness import axis, column, det, exp_step, isolate, solve
import geo005_independent as independent


ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-005-contract-v1.json"
PIN = "08f3181b3efb61667a1ec0a15beb069ae84ad55d6cbf7816fea8ead1b8bd785f"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo005.json"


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

    def shell(wave,lo,hi):
        d = wave*(val("Z")+val("Y")*wave)
        X,Y = G[:4,:4]*wave,G[4:,4:]*wave
        core = M+E*(d-m)
        X[:3,:3] += core+np.outer(U,U)*(2*(l+2*g*p))
        Y[:3,:3] += core+E*(4*e*r)
        for H in (X,Y):
            H[:3,3]=H[3,:3]=U*(-2*e)
        X[3,3],Y[3,3] = 1+3*r*r-2*w,1+r*r-2*w
        T = Y@X
        E4 = axis(4)
        if lo is None:
            return np.block([[E4*0,Y],[-X,E4*0]]),X,Y
        rate2 = isolate(lambda v: det(T+E4*v),lo,hi,79)
        rate = rate2.sqrt()
        xx = column(T+E4*rate2,2)
        xx = xx/(L[:4]@xx)
        yy = -(X@xx)/rate
        W = np.concatenate((xx,yy))
        A = np.block([[E4*0,Y],[-X,E4*0]])
        return A,T,X,Y,W,rate

    data = {2:shell(k,".000200",".000201"),4:shell(k*2,".000193",".000195")}
    fast,slow = data[2][-1],data[4][-1]
    check("chart_gap",2*slow.l>fast.h and slow.h<fast.l)
    step = {j:exp_step(v[0],fast) for j,v in data.items()}
    A4,_,X4,Y4,U4,_ = data[4]
    for j,v in data.items():
        check("eigen"+str(j),all(z.l<=0<=z.h for z in v[0]@v[4]-v[4]*v[5]))
        check("visible"+str(j),(L@v[4]).l>F(".99999") and (L@v[4]).h<F("1.00001"))
    h = L@(step[4]@U4)
    pairing = U4[:4]@X4@U4[:4]-U4[4:]@Y4@U4[4:]
    A8,X8,Y8 = shell(4*k,None,None)
    V = np.array([I(0)]*4+list(U/(2*p))+[I(0)])
    response = L@(exp_step(A8,fast)@V)
    energy = V[4:]@Y8@V[4:]/8
    bound2 = 8*energy*(L[:4]@solve(X8,L[:4]))
    for label,H in [("X",X8),("Y",Y8)]:
        check("positive_"+label,all(det(H[:j,:j]).l>0 for j in range(1,5)))
    check("response_bound",0<bound2.l<=bound2.h<F("1.02"))

    # Witness inputs in density coordinates; no change to H or clock.
    beta = I(F(39,1000))
    eta = I(F(1,200))
    root = I(2).sqrt()
    a = I(1)/root
    d = I(F(1,2))
    c = ((1-d*d)/2).sqrt()
    alpha = (1-2*beta*beta).sqrt()
    correction = (a-(a*a+4*energy*eta**2/pairing).sqrt())/2
    check("restored",0<correction.l<=correction.h<F(1,10**8))
    out = dict(slow=slow,h=h,pairing=pairing,response=response,energy=energy,
               bound2=bound2,correction=correction)
    end_q = root*((a-correction)*h+correction/h)/(2*a)
    qlo = root*(a-correction)*h/(2*a)
    mmax = eta*bound2.sqrt()/(2*a)
    check("time_convex", (qlo*beta-2*mmax).l>0)
    check("x_aligned", (qlo*alpha-c).l>0)
    check("mixed_excluded", (c+d-2*root*beta-4*mmax).l>0)
    for name,q,m,n in [("initial",root,I(0),2),("final",end_q,eta*response/(4*a),4)]:
        out[name] = d-c+2*q*beta+4*m
        peaks = []
        for x,y,z in product((-1,1),repeat=3):
            margins = [c*x*(y+z)+2*q*alpha,c*x*y+d*y*z+2*q*beta+4*m,
                       c*x*z+d*y*z+2*q*beta+4*m]
            signs = [v.sign() for v in margins]
            if min(signs)>0:
                peaks.append((x,y,z))
        check("peaks_"+name,len(peaks)==n and all(y==z for x,y,z in peaks))
    check("transition",out["initial"].h<0<out["final"].l)
    check("no_drive_control",(d-c+2*root*beta).h<0)
    check("witness_order",d.h<c.l)
    return out


def geometry(check):
    signs = list(product((-1,1),repeat=3))
    # Exact tags at capped-octahedron vertices; distinct signed cap
    # and shell labels yield the dual incidence without counting by eye.
    tags = []
    for i,j in combinations(range(3),2):
        for cap,second in ((i,j),(j,i)):
            for u,v in product((-1,1),repeat=2):
                diagonal = [s for s in signs if s[cap]==u and s[second]==v]
                tags.append(frozenset([(cap,u)]+diagonal))
    faces = set().union(*tags)
    edges = set(pair for v in tags for pair in combinations(sorted(v),2))
    check("simple",len(set(tags))==24 and all(len(v)==3 for v in tags))
    check("edges",len(edges)==36 and all(sum(set(e)<=v for v in tags)==2 for e in edges))
    sizes = sorted(sum(s in v for v in tags) for s in faces)
    check("faces",sizes==[4]*6+[6]*8)
    check("rank_margin",3*F(1,100)**2+3*F(1,100)<F(1,4))
    check("sharp_wall",F(3,10)**2+F(4,10)**2==F(1,4))
    check("shift_separation",len({x+3*y+9*z for x,y,z in signs})==8)
    # In the four-site lift the squared distances are
    # (i^2+2*j^2+2*k^2)/4 in its orthogonal primitive frame.
    short = [i*i+2*j*j+2*k*k for i,j,k in product(range(-1,2),repeat=3)]
    check("four_site_distances",[short.count(q) for q in (1,2,3)]==[2,4,8])
    sample = independent.cells()
    for key in ["balanced","shifted"]:
        check("halfspaces:"+key,sample[key]==[len(tags),len(edges),sizes])
    check("ties",sample["balanced_distances"]==1 and sample["shifted_distances"]==8)
    check("product_box",sample["four"]==[8,12,[4]*6])
    return sample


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
    oracle = dict(slow=(".0139",".0140"),h=("1.976","1.977"),pairing=(-1295,-1294),
                  response=(".83951",".83952"),energy=(".07472",".07473"),
                  bound2=("1.016","1.017"),correction=("2e-9","2.1e-9"),
                  initial=("-.002064","-.002063"),final=(".002601",".002602"))
    # Test boxes above are reporting oracles, not model parameters.
    second = independent.audit(P,theory)
    check("same_keys",set(oracle)==set(second)==set(coeff))
    for name,(a,b) in oracle.items():
        w = coeff[name]
        check("box:"+name,F(a)<w.l<=w.h<F(b))
        x = F(second[name])
        check("secondary:"+name,max(abs(w.l-x),abs(w.h-x))<F(1,10**14))
    cells = geometry(check)
    # Test a fully anisotropic, four-global-peak chart preparation.
    previous = source("/2026-12-13-geo004.json")["enclosures"]
    def prior(key):
        return I(*previous[key])
    root = I(2).sqrt()
    mid = I(F(171,400)).sqrt()
    for key in "CD":
        loss = 4*prior("B"+key)*(mid-F(1,10))/root-3*prior("A"+key)
        check("plane_optimum:"+key,loss.l>0)
    check("plane_corners",(4*root*coeff["h"]*mid).l>1)
    check("plane_z",F(1,10)>0 and F(3,4)**2+F(171,400)+F(1,10)**2==1)
    return dict(id="R-596",source_sha256=pins,contract_sha256=PIN,
                verifier_sha256=digest(Path(__file__)),secondary_sha256=digest(Path(independent.__file__)),
                checks=checks,enclosures={k:v.bounds() for k,v in coeff.items()},independent=second,cells=cells,
                scope="Certified curvature endpoints, independent Hessian check, geometric tags. Transfer and stability in note.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryTopology.lean"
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
    print(f"GEO005: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

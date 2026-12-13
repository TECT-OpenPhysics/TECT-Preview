"""GEO004: exact mixed EXCH triad coefficients and aligned versus free slow phases."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from math import factorial
from pathlib import Path

import numpy as np

from geo002_growth import I, det, digest, harness
import geo004_independent as independent


ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-004-contract-v1.json"
PIN = "58adf7466c8bd2c9f307061d32d4d44df03cdd7c3a9b286134656f72c37d0efc"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo004.json"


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
    scale,degree = 7,44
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
    out = dict(slow=slow,h=h,pairing=pairing)
    magnification = {2:I(2),4:h}
    wave = {2:k,4:2*k}
    def differential(v):
        A = F8*0
        for D,J,K,q in rows:
            j = D@v
            z = j-(rho@v)*q-L*((K@v)/(p+floor))
            half = np.outer(j,J)*a+(np.outer(j,K)+np.outer(z,J))*b+np.outer(z,K)*c
            A += half+half.T
        return A

    def local_square(W):
        xx,yy = W[:4],W[4:]
        x,B,y,C = xx[:3],xx[3],yy[:3],yy[3]
        read = x@x+y@y
        lin = L@W
        slope = l+2*g*p
        real = U*(slope*read+g*lin**2)+x*(slope*lin)-(x*B+y*C)*(2*e)
        imag = y*(slope*lin)+(y*B-x*C)*(2*e)
        local = np.array([*real,r*(3*B*B+C*C)-e*(x@x-y@y),*imag,2*r*B*C-2*e*(x@y)])
        return local

    def forced(o,i,j):
        _,T,X,Y,_,_ = data[o]
        v,u = data[i][4],data[j][4]
        freq = data[i][-1]+data[j][-1]
        ki,kj,ko = wave[i],wave[j],wave[o]
        grad = np.array([v@differential(pivot)@u for pivot in F8])
        current = ((differential(v)@u)*(ko+kj-ki)+(differential(u)@v)*(ko+ki-kj)
                   +grad*(ki+kj-ko))/4
        R = (local_square(v+u)-local_square(v-u))/4+current
        zx = solve(T+axis(4)*freq**2,R[4:]*freq-Y@R[:4])
        zy = (-R[:4]-X@zx)/freq
        Z = np.concatenate((zx,zy))
        check(f"jet{o}{i}{j}",all(z.l<=0<=z.h for z in
              Z*freq-data[o][0]@Z-np.concatenate((R[4:],-R[:4]))))
        read = (v@rho@u)/2
        grow = magnification[i]*magnification[j]
        return (grow-magnification[o])*(L@Z+read), L@(Z*grow-step[o]@Z)

    for o,i,j in [(2,2,2),(2,2,4),(4,2,2)]:
        out[f"C{o}{i}{j}"],out[f"D{o}{i}{j}"] = forced(o,i,j)
    for key in "CD":
        out["A"+key] = 2*out[key+"222"]
        out["B"+key] = 4*out[key+"224"]+h*out[key+"422"]
    return out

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
    # Rounded TEST oracles, never used to compute coefficients.
    oracle = dict(slow=(".0139",".0140"),h=("1.976","1.977"),pairing=(-1295,-1294),
                  C222=(962538,962539),C224=(465569,465570),C422=(972718,972719),
                  D222=(321662,321663),D224=(158005,158006),D422=(318110,318111),
                  AC=(1925076,1925077),BC=(3785293,3785294),
                  AD=(643324,643325),BD=(1260910,1260911))
    secondary = independent.audit(P,theory)
    check("same_keys",set(oracle)==set(secondary)==set(coeff))
    for name,(lo,hi) in oracle.items():
        z = coeff[name]
        check("box:"+name,F(lo)<z.l<=z.h<F(hi))
        x = F(secondary[name])
        check("independent:"+name,max(abs(z.l-x),abs(z.h-x))<F(1,10**9))
    # Ordered Fourier products for a real basis, no triangle multiplicity guess.
    shell = {j:[p for p in product(range(-2,3),repeat=3) if sum(x*x for x in p)==j]
             for j in (2,4)}
    check("shell_counts", [len(v) for v in shell.values()]==[12,6])
    def add(v,w):
        return tuple(x+y for x,y in zip(v,w))
    for i,j,o in product(shell,repeat=3):
        count = sum(add(v,w) in shell[o] for v in shell[i] for w in shell[j])
        check(f"triad{i}{j}{o}", count=={6:48,8:24}.get(i+j+o,0))
    # Fixed-s witness via direct Fourier convolution. Normalize z=1/2
    # and compare with the best shift of the positive balanced orbit.
    two,three = I(2).sqrt(),I(3).sqrt()
    def moments(z):
        sides = ((1-z*z)/2).sqrt()
        f = {n:(z if n[0]==0 else sides)/2 for n in shell[2]}
        s = {(j,0,0):I(1)/two for j in (-2,2)}
        def triple(g):
            return sum(f[v]*f[w]*g.get(add(v,w),0) for v in f for w in f)
        return triple(f),triple(s)
    test,ref = moments(I(F(1,2))),moments(I(1)/three)
    for key,left,right in [("C","3.200","3.201"),("D","3.210","3.211")]:
        A,B = coeff["A"+key],coeff["B"+key]
        difference = A*(test[0]-ref[0])+B*(test[1]-ref[1])
        check("strict_witness:"+key,difference.l>0)
        # For all b/a>0, derivative at the best balanced translate.
        check("axial_slope:"+key,(-two*B/three).h<0)
        critical = 2*(two+three)*A/B
        check("free_ratio:"+key,F(left)<critical.l<=critical.h<F(right))
        coeff["threshold"+key] = critical
        coeff["witness"+key] = difference
    check("separate_switches",coeff["thresholdC"].h<coeff["thresholdD"].l)
    return dict(id="R-595",source_sha256=pins,contract_sha256=PIN,
                verifier_sha256=digest(Path(__file__)),secondary_sha256=digest(Path(independent.__file__)),
                checks=checks,enclosures={k:v.bounds() for k,v in coeff.items()},independent=secondary,
                scope="Mixed triad intervals and shell witnesses. Analytic restoration, optimization and exit in note.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryRobustness.lean"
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
    print(f"GEO004: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

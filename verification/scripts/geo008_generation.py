"""GEO008: exact shell-8 transfer, generated quadratures and curvature bounds."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from geo004_robustness import axis, isolate, solve, column, exp_step
from pathlib import Path

import numpy as np

from geo002_growth import I, det, digest, harness
import geo008_independent as independent


ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-008-contract-v1.json"
PIN = "9667d833b36cc5f2c258721ef10779b29fe7a7c8c7e036cd507567eb8ae52714"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo008.json"


def model(P, parent, params, check):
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
            return np.block([[E4*0,Y],[-X,E4*0]]),T,X,Y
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

    A8,B8,X8,Y8 = shell(k*4,None,None)
    E8 = exp_step(A8,fast)
    Lii = np.concatenate((L[4:],L[:4]))
    weights = {2:I(params["share_squared"])*I(params["d"])**2,
               4:(1-I(params["share_squared"]))*4*I(params["beta"])**2}
    out.update(fast=fast)
    target = F8[:,0]*0
    slope8, end = target.copy(),target.copy()
    oldsquare, newsquare = I(0),I(0)
    for j in (2,4):
        v = data[j][4]
        freq = 2*data[j][-1]
        # R-595 section 3, recomputed at output shell 8.
        grad = np.array([v@differential(unit)@v for unit in F8])
        current = ((differential(v)@v)*(8*k)+grad*(2*wave[j]-4*k))/4
        R = local_square(v)+current
        src = np.concatenate((R[4:],-R[:4]))
        zx = solve(B8+axis(4)*freq**2,R[4:]*freq-Y8@R[:4])
        zy = (-R[:4]-X8@zx)/freq
        Z = np.concatenate((zx,zy))
        check("resolvent"+str(j),all(z.l<=0<=z.h for z in Z*freq-A8@Z-src))
        square = (v@rho@v)/2
        coef = weights[j]
        grow = magnification[j]**2
        target += Z*coef
        slope8 += src*coef
        end += (Z*grow-E8@Z)*coef
        oldsquare += coef*square
        newsquare += coef*square*grow
        out.update({key+str(j):v0 for key,v0 in
                    dict(sourceR=L@src,sourceI=Lii@src,weight=coef,square=square,
                         forcedR=L@Z,forcedI=Lii@Z).items()})
    out.update(initial_square=oldsquare,end_square=newsquare, end_density=newsquare+L@end,
               startR=L@slope8,startI=Lii@slope8,endR=L@end,endI=Lii@end)
    boxes = [(".009",".010"), (".1815",".182"), (".290",".291"), (".330",".331")]
    roots = [isolate(lambda x: det(B8-axis(4)*x), lo, hi, 80) for lo, hi in boxes]
    osc = -A8@A8
    reference = np.array([I(0)]*4+list(U/(2*p))+[I(0)])
    check("reference", (Lii@reference).l<=1<=(Lii@reference).h)
    rec = target.copy()
    for i,x in enumerate(roots):
        Pj = F8.copy()
        for j,y in enumerate(roots):
            if j!=i:
                Pj = ((osc-F8*y)@Pj)/(x-y)
        # Signed quadratures of the subtraction, not the growing particular solution.
        cos = -(Pj@target)
        sin = (A8@cos)/x.sqrt()
        rec += cos
        for key,v0 in dict(w=x.sqrt(),cosR=L@cos,cosI=Lii@cos,
                           sinR=L@sin,sinI=Lii@sin,oldSin=L@(A8@(Pj@reference))/x.sqrt()).items():
            out[key+str(i+1)] = v0
    check("zero_initial", all(z.l<=0<=z.h for z in rec))
    return out

def replay():
    if not __debug__:
        raise RuntimeError("Pinned rational arithmetic requires assertions")
    checks = {}
    def check(key, ok):
        if not ok or key in checks:
            raise AssertionError(key)
        checks[key] = True
    def read(p):
        return json.loads((ROOT/p).read_text(encoding="utf8"))

    check("contract",digest(ROOT/CONTRACT)==PIN)
    contract = read(CONTRACT)
    pins, inputs = contract["source_sha256"],contract["inputs"]
    for key,sha in pins.items():
        check("hash:"+key,digest(ROOT/key)==sha)
    def source(suffix):
        return read(next(key for key in pins if key.endswith(suffix)))

    P = source("/production_functional_manifest.json")["parameters"]
    theory = source("/TECT-EXCH-001-contract-v1.json")
    check("matched",inputs==source("/T-055-GEO-006-contract-v1.json")["inputs"])
    data = model(P,theory,inputs,check)
    second = independent.audit(P,theory,inputs)
    check("keys", set(data)==set(second))
    for key,x in data.items():
        v = F(second[key])
        check("angular:"+key,max(abs(x.l-v),abs(x.h-v))<F(1,10**12))
    shells = {j:[v for v in product(range(-2,3),repeat=3) if sum(i*i for i in v)==j]
              for j in (2,4,8)}
    for i,j,n in [(2,2,1),(2,4,0),(4,2,0),(4,4,2)]:
        counts = [sum(tuple(x+y for x,y in zip(v,w))==u for v in shells[i] for w in shells[j])
                  for u in shells[8]]
        check("pair"+str(i)+str(j),len(counts)==12 and set(counts)=={n})
    d = I(inputs["d"])
    beta = I(inputs["beta"])
    c = ((1-d*d)/2).sqrt()
    check("gap",(c-d-2*I(2).sqrt()*beta).l>F(".002"))
    # Test oracles only. The trajectory and signs are computed above.
    for key,(lo,hi) in dict(startR=("16.32","16.33"),startI=(-2082,-2081),
            endR=(-19480,-19479),endI=(8355,8356),end_density=(177568,177569),
            end_square=(197047,197048),initial_square=(49268,49269),
            cosR2=(4792,4793),sinR2=(1280,1281),cosI2=(1304,1305),sinI2=(-4883,-4882),
            w2=(".42617",".42619"),oldSin2=(".9567",".9568"),
            weight2=(".12499",".12501"),weight4=(".003041",".003043"),
            pairing=(-1295,-1294)).items():
        val = data[key]
        check("box:"+key,F(lo)<val.l<=val.h<F(hi))
    check("old_amplitudes", all(data["oldSin2"].l>data["oldSin"+str(i)].h>0 and
                                data["oldSin"+str(i)].l>0 for i in (1,3,4)))
    check("source_signs", all(data["sourceI"+str(j)].h<0<data["sourceR"+str(j)].l for j in (2,4)))
    check("projection", data["weight2"].l==data["weight2"].h==F(1,8) and
          data["weight4"].l==data["weight4"].h==F(1521,500000))
    check("all_real_jets", all(data["forcedR"+str(i)].h<0 for i in (2,4)))
    check("all_imag_jets", all(data["forcedI"+str(i)].l>0 for i in (2,4)))
    check("density_not_cancelled",(data["square2"]+data["forcedR2"]).l>0)
    lead = data["weight2"]*data["forcedI2"]
    check("clock_constant",3052<lead.l<=lead.h<3053)
    ratio = I(inputs["eta"])/lead
    check("clock_scale",0<ratio.l<=ratio.h<F(".000002"))
    data.update(clock_coefficient=lead,benchmark_ratio=ratio)
    return dict(id="R-599", source_sha256=pins,contract_sha256=PIN,checks=checks,
                verifier_sha256=digest(Path(__file__)),secondary_sha256=digest(Path(independent.__file__)),
                enclosures={key:x.bounds() for key,x in data.items()},independent=second,
                scope="Quadratic coefficients in original time. Nonlinear transfer, scale and peak count in note.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryGeneration.lean"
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
    print(f"GEO008: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

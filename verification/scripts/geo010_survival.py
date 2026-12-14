"""GEO010: continuous torus escape via two competing saddles on the R-600 orbit."""
import argparse
from fractions import Fraction
import json
from math import comb
from pathlib import Path

import numpy as np
from flint import arb as R, arb_mat as Mat
import geo010_orbit as orbit
import geo009_crossing as g


ROOT = Path(__file__).resolve().parents[2]
TUBE_PIN = "195aa277703c25aeed54858532d1a7852a78e84417bdac3dd839726953118ada"
RUN = ROOT/"claims/C6-SPACETIME-SIGNATURE/runs/2026-12-14-geo010.json"
assert g.digest(orbit.TUBE)==TUBE_PIN
r1=R(1)
z0=R(0)
A=np.array
ns=g.jx
axis,side=g.hessian[1,:2]
hessian=g.hessian[1,:2]
peak=g.signs[1]
site=g.signs[0]
powers=[np.zeros(9,dtype=object) for _ in range(9)]
powers[0][0]=1
powers[1][1]=1
for i in range(2,9):
    powers[i]=np.roll(powers[i-1],1)*2-powers[i-2]


def bern(k,d,lo,hi,m=4):
    # Degree-elevated Bernstein control values of T_k (d-th derivative).
    a=R(lo)
    h=R(hi)-a
    p=powers[k]
    for _ in range(d):
        p=p[1:]*np.arange(1,len(p)).astype(object)
    f=[sum(p[j]*comb(j,l)*a**(j-l) for j in range(l,len(p)))*h**l for l in range(m+1)]
    return A([sum(f[l]*comb(j,l)/comb(m,l) for l in range(j+1)) for j in range(m+1)])


def basis(d,lo="-1",hi="1"):
    return A([bern(k,d,lo,hi) for k in range(5)])

def spatial():
    i,j,k=ns.T
    p,q=[np.hstack([basis(n,"-1","0"),basis(n,"0","1")]) for n in (0,2)]
    diag=A([bern(k,2,"-1","1",8) for k in range(9)])
    u=basis(1,".4","1")
    v,w,z=[basis(d,"-1","-.4") for d in range(3)]
    def tensor(a,b,c):
        return (a[i,:,None,None]*b[j,None,:,None]*c[k,None,None,:]).reshape(len(ns),-1).T
    return {
        "diag":((diag[j+k]+diag[abs(j-k)]).T/2,672),
        "xx":(tensor(q,p,p),80),
        "yy":(tensor(p,q,p),80),
        "xy":(tensor(u,w,v),256),
        "separate":(2*tensor(p[:,:1]*0+1,w,w)-tensor(p[:,:1]*0+1,z,v)
                    -tensor(p[:,:1]*0+1,v,z),672),
        "anchor":(A([site-peak,-g.hessian[0,0],-g.hessian[0,1],g.hessian[2,2]]),16),
        "axis_left":(A([-bern(n,1,".4","1")[0]*(-1)**int(y+z) for n,y,z in ns])[None,:],16),
        "diag_right":(A([2*bern(y,1,"-.7","1")[0]*bern(z,0,"-.7","1")[0] for _,y,z in ns])[None,:],32)}

def data():
    report=json.loads(orbit.TUBE.read_text())
    assert report["contract"]==orbit.PIN and report["script"]==g.digest(Path(orbit.__file__))
    assert report["scale"]==orbit.SCALE
    assert len(report["slabs"])==56
    for j,slab in enumerate(report["slabs"]):
        if j<4:
            continue
        assert slab["end"]==4*(j+1) and slab["log2_error"]<=-40
        E=R(2)**slab["log2_error"]
        assert R(2)**slab["log2_defect"]<E
        yield 4*j,A([[R(x,1)/orbit.SCALE for x in row] for row in slab["coeff"]]),E/g.t



def global_bounds(runs):
    allf=A([f[0]+A([R(0,r.abs_upper()) for r in abs(f[1:]).sum(0)]) for _,f,_ in runs])
    for name,(w,e) in spatial().items():
        full=g.act(Mat(w.tolist()),allf.T)
        for (tau,f,E),u in zip(runs,full.T):
            idx=[j for j,x in enumerate(u) if not x>e*E+(1 if name in ('diag','xx') and tau<220 else 0)]
            if idx:
                H=g.act(Mat(w[idx].tolist()),f.T).T
                for k in range(32):
                    h=g.region(H,R(2*k+1)/32-1,r1/32)
                    assert all(h>e*E+(1 if name in ('diag','xx') and tau<220 else 0)),(name,tau,k,h[:6])


def edges():
    # A(a) = F(p)-F(1-a,-1,-1); B(b) = F(p)-F(1,b-1,b-1).
    def shift(k,s):
        return [-sum(powers[k][l]*comb(l,j)*s**l*(-1)**j for l in range(j,9))
                for j in range(1,9)]
    return (A([[(-1)**int(y+z)*v for v in shift(x,1)] for x,y,z in ns])[:,:4],
            A([[R(u+v)/2 for u,v in zip(shift(y+z,-1),shift(abs(y-z),-1))]
               for x,y,z in ns]))


pa,pb=edges()


def bound(row,drow,E,direction):
    # Every floating optimum is only a test point. The tangent parabola
    # controls the error at the true maximizer, even for points near zero.
    lim=R(".6") if direction==0 else R(".3")
    slope=16 if direction==0 else 32
    nums=g.fp(row)*np.arange(1,len(row)+1)
    lo,hi=0.,float(lim)
    for _ in range(36):
        mid=(lo+hi)/2
        if np.polynomial.polynomial.polyval(mid,nums)>0:
            lo=mid
        else:
            hi=mid
    x=R(lo)
    assert x>=0 and x<lim
    basis=A([x**j for j in range(len(row))])
    height=x*(row@basis)+R(0,min(2*E,slope*E*x))
    residual=((row*np.arange(1,len(row)+1).astype(object))@basis).abs_upper()+slope*E
    p=height+R(0,residual**2/4)+residual**2/4
    # Interior maximizer by strict derivative signs (before loss).
    u=x+R(0,residual)
    m=drow[-1]
    for coef in drow[-2::-1]:
        m=m*u+coef
    # derivative divided by the maximizing displacement (before loss).
    m+=R(0,5*slope*E)
    return p,m

def pieces(f):
    return (f@pa,f@pb)


def box(components,mid,rad,E):
    left,right=components
    A0=bound(g.region(left,mid,rad),g.region(g.deriv(left)/2,mid,rad),E,0)
    B0=bound(g.region(right,mid,rad),g.region(g.deriv(right)/2,mid,rad),E,1)
    return A0,B0


def rms(f,mid,rad,E):
    row=g.region(f,mid,rad)
    return (g.wt@(row*row)).sqrt()+R(0,E)


def probe(runs,time):
    y=Fraction(str(time))
    s=min(int(y//4)*4,220)
    _,f,E=runs[s//4-4]
    x=(R(y.numerator)/y.denominator-s-2)/2
    (a,da),(b,db)=box(pieces(f),x,z0,E)
    h=g.region(f,x,z0)
    return [h@axis+R(0,16*E),h@side+R(0,16*E),a,b,da,db,rms(f,x,z0,E)]


def life(runs):
    n=16
    for tau,f,E in runs:
        sub=pieces(f)
        for k in range(n):
            m=R(2*k+1)/n-1
            rad=r1/n
            time=tau+4*k/n
            hx,hy=(g.region(f@hessian.T,m,rad))+R(0,16*E)
            assert hy<0 or tau==16,(time,hy)
            if tau<216:
                assert hx<0,(time,hx)
            else:
                assert g.region(g.deriv(f@axis)/2,m,rad)>80*E,(time,hx)
            if tau==220:
                continue
            (a,da),(b,db)=box(sub,m,rad,E)
            if tau<192:
                assert b<a,(time,b,a)
            elif tau==192:
                assert da<0<db,(time,da,db)
            else:
                assert a<b,(time,a,b)
            if 24<=time<218:
                d=rms(f,m,rad,E)
                assert d>R("1.00013") and a>d*R(".000019") and b>d*R(".000019"),(time,d,a,b)
                if 104<=time<208:
                    assert a>d*R(".01") and b>d*R(".01"),(time,d,a,b)
                if 180<=time<196:
                    assert a>d*R(".07") and b>d*R(".07"),(time,d,a,b)
            if time<40:
                assert b<R(".01"),(time,b)
            if 40<=time<196:
                assert db>0,(time,db)
            if 192<=time<219:
                assert da<0,(time,da)


def events(runs):
    checks={}
    def require(key,cond):
        assert cond,key
        checks[key]=True
    def boundtest(key,v,x,y):
        require(key,R(x)<v<R(y))
        checks[key]=[x,y]

    # Enclosures and times are strict test oracles, not trajectory inputs.
    lo,hi="194.144","194.148"
    for ti in [lo,hi]:
        _,_,a,b,*_=probe(runs,ti)
        require("switch "+ti,b<a if ti==lo else b>a)
    tau,f,E=runs[192//4-4]
    assert tau==192
    m=(R(lo)+R(hi)-2*(tau+2))/4
    rad=(R(hi)-R(lo))/4
    d=rms(f,m,rad,E)
    for i,(x,_) in enumerate(box(pieces(f),m,rad,E)):
        boundtest("top P/t "+str(i),x,"2.023","2.025")
        boundtest("top P/D "+str(i),x/d,".098",".099")
    require("last before",probe(runs,"218.698")[0]<0)
    require("first after",probe(runs,"218.702")[0]>0)
    for ti,x,y in [(20,".000004",".000005"),(24,".000076",".000077"),
                   (32,".000500",".000501"),(36,".000496",".000497"),
                   (120,".114",".115"),(180,"1.22","1.23"),
                   (216,".103",".104"),(218,".008",".009")]:
        row=probe(runs,ti)
        boundtest("drop "+str(ti),row[3 if ti<192 else 2],x,y)
    return checks



def constants():
    from geo009_crossing import p,r,a,b,c,pi8,lin,eps,l,g,one
    # Positive series majorants (note, section 4). Strict rational test budgets.
    assert R(".171")<p<R(".172") and p.sqrt()<R(".415") and r<R(".118")
    assert a<R(".0045") and b<R(".001875") and c<R(".002344")
    assert 2*pi8<R(".786")
    for H in lin:
        # Logarithmic norm: symmetric block from X-Y. Bound via the note,
        # and check the full norm by symmetric row sums for the derivative estimate.
        assert all(abs(H).sum(1)<R("3.9"))
    v=4*p*(a+2*b+c)
    assert v<R(".00730")
    assert abs(4*eps*r)<R(".0295") and abs(-4*eps*r+2*(l+2*g*p)*p)<R(".0295")
    assert R(".0295")+12*pi8*pi8*v<R(".044") and 2*r*r<R(".044")
    q0,r0=R(".415"),R(".118")
    def major(x):
        y=q0+x
        z=r0+x
        u=R(".786")*x
        i=one/(R(".171")-2*q0*x-x*x)
        j=2*y*u
        k=j*(1+y*y*i)
        f=a*j+b*k
        h=b*j+c*k
        cur=18*(f*u+h*(u+y*j*i+y*y*u*i+y**3*j*i*i)
                +R(".786")*(f*y+h*(y+y**3*i)))
        return (cur+abs(l)*y**3+g*y**5+2*eps*y*z+z**3+eps*y*y,
                cur,9*(f*j+h*k)/2)
    _,current,energy=major(R(".1"))
    assert current<R(".1") and energy<R(".002")
    j=2*q0*R(".786")
    k=j*(1+q0*q0/R(".171"))
    grad=18*R(".786")*((a*j+b*k)*q0+(b*j+c*k)*(q0+q0**3/R(".171")))
    first=grad+3*abs(l)*q0**2+5*g*q0**4+2*eps*(q0+r0)+3*r0**2+2*eps*q0
    x=R(".01")
    assert (major(x)[0]-major(z0)[0]-x*first)/x**2<R("4")


def compare(runs,v):
    import geo010_independent as ind
    args=g.P,g.parent,g.B,g.W,g.V,v,g.t,g.mu,g.beta
    rough=ind.audit(*args,4)
    fine=ind.audit(*args,8)
    assert set(rough)==set(fine)=={32,36,120,180,216,218,219,224}
    for time,(hx,hy,b,y,a,x) in fine.items():
        assert np.max(np.abs(np.subtract(rough[time],fine[time])))<2e-6
        tau,f,E=runs[min(time//4,55)-4]
        h=g.region(f@hessian.T,R(time-tau-2)/2,z0)+R(0,16*E)
        assert all(abs(h-A([R(hx),R(hy)]))<R(".002"))
        if time<219:
            row=probe(runs,time)
            assert abs(row[2]-R(a))<R(".002") and abs(row[3]-R(b))<R(".002")
            assert -1<y<-.7 and .4<x<1
        else:
            assert abs(a)<1e-7 and abs(x-1)<1e-7 and hx>0
    return dict(steps_per_unit=[4,8],times=sorted(fine),max_repeat_below="0.000002",
                agreement_below="0.002",axial_exit_lost_at_last_two_probes=True)


def main():
    import geo010_independent as ind
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--write-run",action="store_true")
    args.add_argument("--geometry-only",action="store_true")
    args.add_argument("--lean-cache",type=Path)
    args.add_argument("--workers",type=int,default=7)
    opt=args.parse_args()
    if not __debug__:
        raise RuntimeError("Assertions required")
    constants()
    runs=list(data())
    global_bounds(runs)
    life(runs)
    checks=events(runs)
    if opt.geometry_only:
        if opt.write_run:
            args.error("Full rebuild required for issuance")
        print("GEO010: geometry only PASS on pinned tube")
        return
    v=g.initial()
    audit=compare(runs,v)
    print("GEO010: independent cross-check passed",flush=True)
    rebuilt=orbit.run(False,opt.workers)
    assert all(row["log2_error"]<=-40 for row in rebuilt["slabs"])
    result=dict(id="R-601",contract_sha256=orbit.PIN,tube_sha256=TUBE_PIN,
                verifier=g.digest(Path(__file__)),independent=g.digest(Path(ind.__file__)),
                independent_checks=audit,checks=checks,
                geometry=dict(start=runs[0][0],end=rebuilt["slabs"][-1]["end"],
                    quarter_cells=len(runs)*16,strong_concavity_until=220,
                    control="strict coordinate convexity, two paths and exit barrier",
                    drop_over_RMS_above=[[".000019",24,218],[".01",104,208],[".07",180,196]]),
                meaning="Finite episode; maximum of absolute prominence, not of moving ratio.")
    if opt.lean_cache:
        g.harness.SOURCE=ROOT/"verification/lean/Tect/GeometrySurvival.lean"
        kernel=g.harness.run(opt.lean_cache.resolve(),Path.home()/".elan")
        result["partial_lean"]={k:kernel[k] for k in ("compiler_version","toolchain",
            "source_sha256","package_revisions","declarations","exit_code")}
    if opt.write_run:
        if not opt.lean_cache:
            args.error("Issuance requires Lean")
        with RUN.open("x",encoding="utf-8",newline="\n") as out:
            out.write(json.dumps(result,indent=2)+"\n")
    else:
        issued=json.loads(RUN.read_text())
        if not opt.lean_cache:
            issued.pop("partial_lean")
        assert result==issued
    print("GEO010: PASS (full orbit, barrier, lifetime and independent probes)")


if __name__=="__main__":
    main()

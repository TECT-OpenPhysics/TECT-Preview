"""Continuous R-600 orbit extension. Rebuild or check a compact density enclosure."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from pathlib import Path

import numpy as np
from flint import arb as R, arb_mat as Mat
import geo009_crossing as g


ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-010-contract-v1.json"
PIN = "491acd09bd7f08358be798d38a43a39fad26281f88ce5794985612e51a86ba80"
TUBE = ROOT/"claims/C6-SPACETIME-SIGNATURE/runs/2026-12-14-geo010-tube.json"
END = 224
WIDTH = 4
SCALE = 10**13
assert g.digest(ROOT/CONTRACT)==PIN
config = json.loads((ROOT/CONTRACT).read_text())
for name,sha in config["source_sha256"].items():
    assert g.digest(ROOT/name)==sha


@lru_cache(maxsize=2)
def half_grid(m):
    """One of each common reflection pair; weak products have even total parity."""
    assert m%2==0 and m>=10
    x,y,d=g.grid(m)
    def left(a):
        return Mat(a.tolist()[:m**3//2])
    return left(x),left(y),[left(a) for a in d]


def poly(x):
    return np.array([[R(float(v)) for v in row] for row in x]).reshape(len(x),len(g.jx),8)


def propose(start):
    # Float path only. No error assumption enters the a posteriori test.
    raw=g.proposal(start,WIDTH//2,22).reshape(23,len(g.jx),8)
    ids={tuple(x):i for i,x in enumerate(g.jx)}
    for m,idx in enumerate(g.jx):
        k=ids[tuple(idx[[0,2,1]])]
        if m>k:
            raw[:,m]=raw[:,k]
    raw[:,g.L:,g.psi]=0
    return raw.reshape(len(raw),-1)

def ceiling(x):
    # A portable power-of-two upper bound, the strict comparison is in Arb.
    for e in range(-85,1):
        y=R(2)**e
        if x<y:
            return e
    raise ValueError(x)


def certify(x):
    C=poly(x)
    n=len(C)-1
    norms=[g.wnorm(row) for row in C]
    size=sum(norms)
    b=sum(v*4**i for i,v in enumerate(norms))
    assert size<R(".003") and b<R(".01"),(size,b)
    m=10 if size<R(".001") else 12
    g.nodes=half_grid(m)
    ds=g.dct(n)
    Z=g.mat_apply(ds,C)
    V=g.mat_apply(ds,g.deriv(C))/(WIDTH//2)
    d=g.errmax(g.wnorm(w-g.velocity(y)) for w,y in zip(V,Z))
    alias=R(".1")*(size*10)**(m-1)
    defect=R(2*n).sqrt()*(d+alias)+8*b*b/4**(n+1)
    return ceiling(defect),m


def compact(C,known):
    f=g.density(C)
    integers=[]
    for j,row in enumerate(f):
        proposal=[int(round(float(x)*SCALE)) for x in row] if known is None else known[j]
        assert len(proposal)==len(row)
        assert all(abs(x*SCALE-y)<1 for x,y in zip(row,proposal))
        integers.append(proposal)
    return integers


def build(saved,workers):
    g.constants()
    v=g.initial()
    z=g.lifts(v)*g.t
    err=R(0)
    output=[]
    g.nodes=half_grid(10)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs=[]
        start=g.fp(z)
        for j in range(END//WIDTH):
            raw=propose(start)
            start=raw.sum(0).reshape(start.shape)
            jobs.append((raw,pool.submit(certify,raw)))
        for j,(raw,job) in enumerate(jobs):
            de,m=job.result()
            C=poly(raw)
            size=sum(g.wnorm(row) for row in C)
            err+=g.wnorm(z-sum(row*(-1)**i for i,row in enumerate(C)))
            tube=size+R("1e-8")
            assert tube<R(".005")
            rate=R(".022")+R("8")*tube
            err=(err+WIDTH*R(2)**de)*(WIDTH*rate).exp()
            assert err<R("1e-8"),(j,err)
            z=C.sum(0)
            old=None if saved is None else saved[j]
            bound=ceiling(err) if old is None else old["log2_error"]
            guard=de if old is None else old["log2_defect"]
            assert err<R(2)**bound and de<=guard and m in (10,12)
            print("slab",j,"end",(j+1)*WIDTH,"m",m,"log2(defect,error)",de,bound,flush=True)
            cert=compact(C,None if old is None else old["coeff"])
            output.append(dict(end=(j+1)*WIDTH,grid=m,log2_defect=guard,log2_error=bound,coeff=cert))
    return output


def run(write=False,workers=7):
    if not __debug__:
        raise RuntimeError("Assertions required")
    issued=None if write else json.loads(TUBE.read_text())
    data=build(None if write else issued["slabs"],workers)
    tube=dict(contract=PIN,script=g.digest(Path(__file__)),scale=SCALE,
              scope="Each integer represents an interval of radius one before division by scale. "
                    "Add the state and slope error budgets from R-601.",slabs=data)
    if write:
        with TUBE.open("x",encoding="utf-8",newline="\n") as f:
            f.write(json.dumps(tube,separators=(",",":"))+"\n")
    else:
        assert tube==issued
    print("GEO010-ORBIT: PASS",len(data),"slabs")
    return tube


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-tube",action="store_true")
    p.add_argument("--workers",type=int,default=7)
    args=p.parse_args()
    run(args.write_tube,args.workers)

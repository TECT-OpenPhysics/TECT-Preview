"""R-628 exact convolution and noise-budget checks, not a flow solver."""
import argparse
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

import sympy as S

import cell_fringe as previous
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-30"
__version_issued__ = "2026-12-30"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-030-contract-v1.json"
PIN = "2e781a72e125efa5d19185e12d6fedb0d5a103a0473bfb570521a42fc4e5da75"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-30-noisy-record.json"
read, digest = previous.read, previous.digest


def cosine(*k):
    return {tuple(s*m for m in k): Q(1,2) for s in (-1,1)}


def mul(x,y):
    out = {}
    for i,u in x.items():
        for j,v in y.items():
            t = tuple(a+b for a,b in zip(i,j,strict=True))
            out[t] = out.get(t,0)+u*v
    return out


def mean(*terms):
    out = {(0,0,0): Q(1)}
    for term in terms:
        out = mul(out,term)
    return out.get((0,0,0), Q(0))


def witness(cfg,check):
    n,a = cfg["N"], Q(cfg["a"])
    m = cfg["M"]
    axis = cosine(*cfg["mode"])
    check("sixth_inside", cfg["mode"]==[m,0,0] and 0<m<n)
    check("charge_weights", list(map(Q,cfg["charge_weights"]))==[Q(1,2),Q(1)])
    # Fourier coefficients of f^2/F^2 in the axial variable.
    cs = cosine(1,0,0)
    square = mul(cs,cs)
    fourth = mul(square,square)
    check("weight_visible", all(abs(k[0])<=m for k in fourth))
    check("weight_norm", sum(map(abs,fourth.values()))==1)
    check("no_order_sixth", mean(axis,fourth)==0)
    check("axial_even", mean(axis,axis)==Q(1,2) and mean(axis,axis,axis,axis)==Q(3,8))
    check("axial_odd", mean(axis)==mean(axis,axis,axis)==0)
    slopes = []
    for j,(ph,ps) in enumerate(cfg["diagonal_phases_in_pi"]):
        tag = "_"+str(j)
        # Normalize B by c. The sign of the corrective mode is essential.
        b = {}
        for k,w in [((0,n,0),1),((0,0,n),1),((0,n,n),(-1)**ph),
                    ((0,n,-n),a*(-1)**ps)]:
            b.update({l:w*v for l,v in cosine(*k).items()})
        corr = {l:v*(-1)**(3*ph) for l,v in cosine(0,3*n,3*n).items()}
        z = mul(axis,b)  # Z times r/c
        mass = mean(b,b)
        check("mass"+tag, mass==(3+a*a)/2 and mean(corr,corr)==Q(1,2))
        check("orthogonal"+tag, mean(b,corr)==mean(b,z)==mean(corr,z)==0)
        check("z_mass"+tag, mean(z,z)==mass/2)
        slope = 4*mean(b,b,b,corr)
        check("implicit_derivative"+tag,slope==Q(1,2)>0)
        slopes.append(str(slope))
        check("not_old_polynomial"+tag,mean(z,z,z,z)!=Q(9,16)*mass**2)
        check("extremal_radius"+tag,max(max(map(abs,k)) for k in set(b)|set(z)|set(corr))==3*n)
        check("initial_cost"+tag,2*mean(axis,b,z)==mass and
              mean(axis,corr,z)==mean(axis,z,z)==0)
        # Compare the zero-mode expansion coefficient by coefficient.
        for i,t in enumerate(product([b,corr],repeat=2)):
            check("mixed"+tag+"_"+str(i),6*mean(*t,z,z)==3*mean(*t,b,b))
        check("fourth"+tag,mean(z,z,z,z)==Q(3,8)*mean(b,b,b,b))
        check("odd_terms"+tag,all(mean(*t,z)==0 for t in product([b,corr],repeat=3))
              and all(mean(d,z,z,z)==0 for d in [b,corr]))
    check("both_signs", cfg["diagonal_phases_in_pi"]==[[0,0],[1,1]])
    return dict(derivatives_over_c3=slopes, witness_max_mode=3*n)


def budgets(check):
    # Stress fixtures only; not numerical values for any physical witness.
    for i in [1,2,5,19]:
        tag = "_"+str(i)
        e,r,d,f,m,bound = Q(1,(24*i)**8),Q(1,i),Q(1,i*i),Q(i,2),i,2*i
        tau = min(e/8,(e/(1+bound))**2,r*r,d/64)
        rho = tau/(4*(m+1)*(1+f*f))
        check("noise"+tag,0<rho/4+rho/2<rho and 2*(rho/4)<=rho/2)
        check("record"+tag,max(4*m,2*f*f,m+2)*rho<=tau)
        check("transverse"+tag, bound**2*tau<=e*e)
        check("fringe"+tag,e+5*tau<=2*e)
        x=Q(1,24*i)
        check("phase"+tag,x**8==e and 4*x*x<=x/4)
        check("weighted_gain"+tag,6*x*x<=x/4 and tau+4*e<=5*e)
    g,f,u,x=S.symbols("g f u x", nonnegative=True)
    cm=2+2*g*(1+2*f*u)
    check("outer_cost", S.expand(6*cm-(5+8*g+24*g*f*u)-(7+4*g))==0)
    # Complex projection: two arbitrary slots, scaled rational rotation.
    v=S.Matrix([Q(3,5),Q(4,5)])
    w=S.Matrix([-v[1],v[0]])
    I=S.I
    a=v*(2-I)+w*(3+I)
    b=v*I-w*(1-2*I)
    check("projection",v.dot(w)==0 and v.dot(v)==1)
    check("ordered_orthogonality",S.expand((a.adjoint()*b)[0]-(2+I)*I+(3-I)*(1-2*I))==0)
    check("trace_residual", S.expand(S.trace(a*a.adjoint())-abs(v.dot(a))**2-abs(w.dot(a))**2)==0)
    check("transverse_blind",S.expand(v.dot(a)**2-(v.transpose()*a*a.transpose()*v)[0])==0)
    check("wrong_adjoint",S.expand(v.dot(a)**2-(v.transpose()*a*a.adjoint()*v)[0])!=0)
    distance2=(Q(1,16)+1+Q(1,4))/3
    loss=Q(7,8)
    check("distance",distance2==Q(7,16)<Q(3,4)**2 and Q(3,4)<loss**2)
    density=1-2*loss/8
    leakage=4*(1+loss)/32
    initial=2*Q(1,64)
    net=density-leakage-initial
    check("density",density==Q(25,32)>Q(3,4))
    check("defect",leakage==Q(15,64))
    check("transport",net==Q(33,64)>Q(1,2))
    check("discarding_slack",Q(3,4)-Q(1,4)-initial<Q(1,2))
    return {k:str(v) for k,v in dict(distance2=distance2,density=density,
                                      leakage=leakage,initial=initial,transport=net).items()}


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)
    checks = {}

    def check(key, truth):
        if not truth or key in checks:
            raise ValueError(key)
        checks[key] = True

    old = read(previous.RUN)
    old.pop("partial_lean")
    check("R627_replay", previous.verify()==old)
    ref=read(previous.CONTRACT)
    check("fixed",all(spec[k]==ref[k] for k in ("scope","inputs","observable","order")))
    check("channels",all(spec["readout"][k]==ref["readout"][k]
                         for k in ("geometry","mesh","cell","fringe")))
    check("new_noise",spec["readout"]["noise"]!=ref["readout"]["noise"])
    evidence=witness(spec["inputs"],check)
    margins=budgets(check)
    return dict(id="R-628",contract_sha256=PIN,verifier_sha256=digest(Path(__file__)),
                checks=checks,inherited_R627=len(old["checks"]),witness=evidence,
                relative_bounds=margins,scope="Finite algebra controls only; analytic estimates in the note.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/NoisyRecord.lean"
        full = harness.run(args.lean_cache.resolve(), Path.home()/".elan")
        result["partial_lean"] = {k: full[k] for k in ("compiler_version", "toolchain",
                                  "source_sha256", "package_revisions", "declarations", "exit_code")}
    if args.write_run:
        with RUN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(result, indent=2)+"\n")
    else:
        known = read(RUN)
        if not args.lean_cache:
            known.pop("partial_lean")
        if result != known:
            raise ValueError("Run drift")
    print("NOISY-RECORD: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

"""EXCH-019: exact difference-jet and power audit. Not a uniqueness verifier."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path

import sympy as s

from exch018b_lines import PINS as PARENT, RUN as OLD_RUN, digest, harness, replay as prior


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch019.json"
PINS = {
    **PARENT,
    "verification/scripts/exch018b_lines.py":
        "586b171bce17adcfc7974c5e0e4adfe1ea31319bd14bb014f2db1356ce178468",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch018b.json":
        "927d92fd37a5ae21732f4cfebbc30d24223c1bbff50b5697114fe7a01e684663",
    "strategy/physical-candidates/TECT-EXCH-018B-result-v1.json":
        "1885f330a46d3cb02a3b9137f0a30eab636d1a4df101df672bd9d2665c6af798",
    "claims/C6-SPACETIME-SIGNATURE/notes/vector-residual-261213-v1.0.tex.txt":
        "be2ef1f80d6f910410c6a8cb1ca11b0cfd1227cc708e471c39cc3e829a90e410",
    "claims/C6-SPACETIME-SIGNATURE/notes/vector-residual-261213-v1.0.pdf":
        "6c12af53e251dce229f57b42ec72a324ceae2e35b973afa9e8c54d1ae3f8a85f",
    "verification/lean/Tect/ExchangeResidual.lean":
        "011251cfcd19f1824028e317c910ad3b401f2b62116f05aa7db7a97171ecc872",
}


def jets(check, parameters, degenerate):
    """Differentiate original complex currents vs real block assembly on test jets."""
    dr, dm, mass, al, be, jj, jk, kk = [s.Rational(str(parameters[key])) for key in
        ("rho_regularizer","classii_mass_regularizer","M_X","alpha_X","beta_X","cJJ","cJK","cKK")]
    a,b,c = [x/(mass**2+dm) for x in (jj*al**2,jk*al*be,kk*be**2)]
    I = s.I
    # Full-vector test inputs, not a flow or source parameter replacement.
    z = (s.Matrix([1+2*I, 2-I, -1+I]) if degenerate else
         s.Matrix([3+2*I, 5-7*I, -2+4*I]))
    g = s.Matrix([2-3*I, 1+I, -2+I])
    w = s.Matrix([3-I, 1-2*I, 2+I])
    v = s.Matrix([1+I, 3-2*I, -1])
    t,u = s.symbols("t u",real=True)
    origin = {t:0,u:0}
    y, dy = z+(t+I*u)*w, g+(t+I*u)*v
    rho = s.expand(y.dot(y.conjugate()))
    grho = 2*s.re(y.conjugate().dot(dy)).expand()

    def real(x):
        return s.Matrix.vstack(s.re(x),s.im(x))

    def trace(mat):
        return mat.subs(origin)

    generators = (s.Matrix([[0,1,0],[1,0,0],[0,0,0]]),
                  s.Matrix([[0,-I,0],[I,0,0],[0,0,0]]),s.diag(1,-1,0))
    for index,T in enumerate(generators,1):
        j = 2*s.re(dy.conjugate().dot(T*y)).expand()
        k = j-s.expand(y.conjugate().dot(T*y))*grho/(rho+dr)
        direct = trace(s.diff(a*j*j/2+b*j*k+c*k*k/2,t,u))
        mat = s.re(T).row_join(-s.im(T)).col_join(s.im(T).row_join(s.re(T)))
        x = real(y)
        p = 2*mat*x
        q = p-2*x*x.dot(mat*x)/(x.dot(x)+dr)
        def form(one,two):
            jp,kp = one.dot(p),one.dot(q)
            jg,kg = two.dot(p),two.dot(q)
            return a*jp*jg+b*(jp*kg+kp*jg)+c*kp*kg
        left,right = real(v),real(I*v)
        grad = real(g)
        slots = (trace(form(left,right)),
                 trace(s.diff(form(left,grad),u)),
                 trace(s.diff(form(right,grad),t)),
                 trace(s.diff(form(grad,grad),t,u))/2)
        label = ("degenerate" if degenerate else "generic")+f"_generator_{index}"
        check(label+"_mixed_hessian", s.cancel(direct-sum(slots))==0)
        if not degenerate:
            check(label+"_omission_detected", all(s.cancel(r)!=0 for r in slots))
        elif index==1:
            check(label+"_blind_spot", any(s.cancel(r)==0 for r in slots))

    if degenerate:
        return

    # Generic real symmetric Hessian basis, including cross blocks.
    dim = 2*len(w)
    U = s.eye(dim).col_join(I*s.eye(dim))
    r = w.col_join(v)
    for i in range(2*dim):
        for l in range(i+1):
            H = s.zeros(2*dim)
            H[i,l] = H[l,i] = 1
            lhs = real(r).dot(H*real(I*r))
            rhs = s.im(r.conjugate().dot(U.T*H*U*r.conjugate())/2)
            if s.expand(lhs-rhs)!=0:
                raise AssertionError(("antilinear",i,l))
    check("symmetric_basis_all_pairs", U.rows==2*dim)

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
    check("R588_replay", parent==prior())
    parameters = json.loads((ROOT/next(p for p in PINS if
        p.endswith("/production_functional_manifest.json"))).read_text(encoding="utf-8"))["parameters"]
    jets(check,parameters,True)
    jets(check,parameters,False)

    x,y,p,q,l,k,a,b = s.symbols("x y p q l k a b",real=True)
    z,w,X,eta = x+s.I*y, p+s.I*q, l+s.I*k, a+s.I*b
    def exchange(sign):
        zz,xx = z+sign*w/2, X+sign*eta/2
        return -2*xx*s.conjugate(zz)*s.conjugate(w)-zz**2*s.conjugate(eta)
    check("exchange_skew",s.im(s.expand(exchange(1)-exchange(-1)+2*X*s.conjugate(w)**2))==0)
    cube = lambda v: v**2*s.conjugate(v)
    check("cubic_midpoint", s.expand(cube(X+eta/2)-cube(X-eta/2)-
        (2*X*s.conjugate(X)+eta*s.conjugate(eta)/4)*eta-X**2*s.conjugate(eta))==0)
    check("cubic_test",s.im(s.expand((cube(X+eta/2)-cube(X-eta/2))*s.conjugate(eta)
          -X**2*s.conjugate(eta)**2))==0)
    A,B,C,D,g=s.symbols("A B C D g")
    P = lambda t:t**2-g*t
    check("phase",s.expand(P(C)-P(B)-(C-B)*(C+B-g))==0)
    check("parallel",s.expand(B*(C+A-B)**2-A*(C+B-A)**2-
        (B-A)*((C-A-B)**2-4*A*B))==0)
    # j,k are signed 1D modes here; sum per coordinate in dimension three.
    m = x+y
    grad_cross = -(m-x)*(-y)-(m-y)*(-x)
    rho_correction = -x*y-(m*(-y)+m*(-x))
    check("scalar_mixed",s.expand(grad_cross-(x*x+y*y))==0)
    check("scalar_both_coefficient_branches",s.expand(rho_correction-(m*m-x*y))==0)
    # Regression: m=0 can occur despite the large smaller input test.
    mode = (2,1,1)
    rad = sum(j*j for j in mode)
    contract = json.loads((ROOT/next(p for p in PINS if p.endswith(
        "/TECT-EXCH-001-contract-v1.json"))).read_text(encoding="utf-8"))
    side = int(contract["scope"]["space"].split("side-")[1].split()[0])
    for pi_bound in (F(314,100),F(22,7)):
        shift = -F(str(parameters["Z"]))/F(str(parameters["Y"]))/(2*pi_bound/side)**2
        check("zero_output_"+str(pi_bound),rad>1 and abs(2*rad*(rad-shift))<1)

    near = F(5,12)
    low = F(4,7)
    width = F(15,4)
    dimension = len(mode)
    cap = near/4
    powers = {"cap_volume":4*cap-F(1,2),
              "small_strip":near/2-F(1,4)}
    envelope = max(2+low*(F(dimension,2)-2), F(dimension,2))
    powers.update(filtered_absolute=envelope-2, endpoint=envelope-width,
                  differentiated=envelope+2-width)
    for label, exponent in powers.items():
        check(label,exponent<0)
    for r in range(3):
        alpha=F(2+r,4)
        check(f"increment_{r}",-2*alpha+2*(1-alpha)==-r)
        check(f"translation_{r}",r+low*(2+F(dimension,2))-4*alpha==0)
    check("margin_oracles",powers["small_strip"]==-F(1,24) and
          powers["differentiated"]==-F(1,28))
    check("absorption",s.expand(1-x-(1-x)/4-(1-x)/4-(1-x)/2)==0)
    return dict(id="R-589",source_sha256=PINS,verifier_sha256=digest(Path(__file__)),
                checks=checks,powers={label:str(val) for label,val in powers.items()},
                scope="Partial Hessian, sign and exponent audit. Not an estimate of the retained integral.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/ExchangeResidual.lean"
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
    print(f"EXCH019: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

"""GEO002. Rational enclosures for the exact mixed Hamiltonian blocks."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import permutations, product
import json
from math import isqrt
from pathlib import Path

import numpy as np
import sympy as sp

import pah_v2_gd001_lean as harness
import geo002_independent as secondary

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo002.json"
CONTRACT = "strategy/physical-candidates/T-055-GEO-002-contract-v1.json"
PIN = "a4e19c2a11574d574b2689b9ea084c4221c5d8ac3cb1c06b455b88b9ed3c3622"
UNIT = 10**48  # computation precision; all operations round out


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def down(x):
    return (x.numerator * UNIT) // x.denominator


class I:
    """Closed rational intervals with endpoints on the grid 1/UNIT."""
    def __init__(self, a, b=None):
        a, b = F(a), F(a if b is None else b)
        assert a <= b
        self.l, self.h = F(down(a), UNIT), -F(down(-b), UNIT)

    def __neg__(self):
        return I(-self.h, -self.l)

    def __add__(self, other):
        v = interval(other)
        return I(self.l + v.l, self.h + v.h)

    __radd__ = __add__

    def __sub__(self, other):
        return self + (-interval(other))

    def __rsub__(self, other):
        return -self + other

    def __mul__(self, other):
        v = interval(other)
        z = [x*y for x in (self.l, self.h) for y in (v.l, v.h)]
        return I(min(z), max(z))

    __rmul__ = __mul__

    def __truediv__(self, other):
        v = interval(other)
        assert v.l*v.h > 0
        return self * I(1/v.h, 1/v.l)

    def __pow__(self, n):
        assert isinstance(n, int) and n >= 0
        u = I(1)
        for _ in range(n):
            u = u*self
        return u

    def sqrt(self):
        return I(F(isqrt(down(self.l)*UNIT), UNIT),
                 F(isqrt(down(self.h)*UNIT)+1, UNIT))

    def sign(self):
        if self.l > 0:
            return 1
        if self.h < 0:
            return -1
        raise ArithmeticError("unresolved sign")

    def bounds(self):
        return [str(self.l), str(self.h)]


def interval(x):
    return x if isinstance(x, I) else I(x)


def det(A):
    value = I(0)
    for order in permutations(range(len(A))):
        term = I(1)
        for i,j in enumerate(order):
            term = term*A[i,j]
            if sum(k>j for k in order[:i])%2:
                term = -term
        value += term
    return value


def replay():
    checks = {}

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks[name] = True

    def read(key):
        return json.loads((ROOT/key).read_text(encoding="utf-8"))

    check("contract", digest(ROOT/CONTRACT)==PIN)
    pins = read(CONTRACT)["source_sha256"]
    for name,pin in pins.items():
        check("hash:"+name, digest(ROOT/name)==pin)

    def source(suffix):
        return read(next(p for p in pins if p.endswith(suffix)))

    params = source("/production_functional_manifest.json")["parameters"]
    theory = source("/TECT-EXCH-001-contract-v1.json")
    val = lambda k: F(str(params[k]))
    L, Z, Y, R, l, g, lock = map(val, ("Lx","Z","Y","r","lambda","gamma","k_lock"))
    e = F(theory["model"]["inserted_parameters"]["epsilon"])
    S = -3*l/(4*g)
    check("domain", L==val("Ly")==val("Lz")==16 and S*L**3/2==F(11008,27)
          and not val("eta_shell") and params["z0"]==[1]*3)
    diag = [F(str(x))+lock for x in params["family_masses"]]
    M = sp.diag(*diag)-sp.ones(3)*lock/3
    cp = M.charpoly().as_poly()
    ml,mh = F(".02811617233511"),F(".02811617233512")  # R-158 bracket
    check("internal", cp.count_roots(-sp.oo,ml)==0 and cp.count_roots(ml,mh)==1)
    m = I(ml,mh)
    v = np.array([I(1)/(x-m) for x in diag], dtype=object)
    u = v / (v@v).sqrt()
    def mu(r):
        p = S-2*r**2
        return R+m+l*p+g*p**2-2*e*r

    def f(r):
        return (1+r**2-2*mu(r))*r-e*(S-2*r**2)

    x = sp.Symbol("x")
    p0 = S-2*x**2
    energy = ((R+ml)*p0/2+l*p0**2/4+g*p0**3/6+x**2/2+x**4/4-e*p0*x)
    check("equation", sp.expand(energy.diff(x) - ((1-2*(R+ml+l*S+g*S**2))*x+
          6*e*x**2+sp.Rational(186,100)*x**3-8*g*x**5-e*S))==0)
    check("convex", 1-2*mu(I(0)).h>0 and (I(S/2).sqrt().h<F(1,3)) and
          3*F("1.86")-40*g*S/2==-F(".87") and 12*e>F(".87")/3)
    r = I(".1175720768512",".1175720768514")  # candidate isolating interval
    check("root", f(I(r.l)).h<0<f(I(r.h)).l and 2*r.h**2<S)
    p = S-2*r**2
    t = p.sqrt()
    w = mu(r)
    check("constant_block", (2*p*(l+2*g*p)*(1+3*r*r-2*w)-4*e**2*p).l>0)

    def atan(q,n):
        return sum(F((-1)**i,(2*i+1)*q**(2*i+1)) for i in range(n))

    pi = 16*I(atan(5,26),atan(5,27))-4*I(atan(239,8),atan(239,9))
    h = (2*pi/L)**2
    check("no_soft_rounding", Y>0 and (h*6*Y+Z).l>0 and (h*5*Y+Z).h<0)
    a0,b0 = val("alpha_X"),val("beta_X")
    den = val("M_X")**2+val("classii_mass_regularizer")
    a,b,c = val("cJJ")*a0*a0/den,val("cJK")*a0*b0/den,val("cKK")*b0*b0/den
    check("current_positive", a>0 and a*c>b*b and (1+r*r-2*w).l>0)
    eye = np.eye(3,dtype=int).astype(object)
    pi2 = np.diag([1,1,0]).astype(object)
    xi = np.array([-u[1],u[0],I(0)])
    D = eye-np.outer(u,u)*(p/(p+val("rho_regularizer")))
    U = u@pi2@u
    Cx = (pi2*a+(pi2@D+D@pi2)*b+D@pi2@D*c)*U
    Cy = np.outer(xi,xi)*(a+2*b+c)
    base = np.diag(diag)-lock/3-eye*m
    # Root-separating test points in units of 10^-6 (not derived outputs).
    cuts = {1:[0,2000,7000,11000,20000],2:[-201,-200,5000,20000,40000],
            3:[0,1000,8000,20000,40000],4:[-195,-193,5000,20000,40000],
            5:[0,2000,7000,11000,20000]}
    blocks = {}
    for n,points in cuts.items():
        k = n*h
        d = k*(Y*k+Z)
        def block(psi, chi):
            H = np.empty((4,4),dtype=object)
            H[:3,:3] = base+eye*d+psi
            H[3,:3] = H[:3,3] = u*(-2*e*t)
            H[3,3] = chi
            return H
        X = block(np.outer(u,u)*(2*p*(l+2*g*p))+Cx*(4*p*k), 1+3*r*r-2*w)
        B = block(eye*(4*e*r)+Cy*(4*p*k), 1+r*r-2*w)
        T = B@X
        signs = [det(T-np.eye(4,dtype=int).astype(object)*I(F(z,10**6))).sign()
                 for z in points]
        check(f"four_simple_{n}", signs==[1,-1,1,-1,1])
        obs = {}
        if points[0]<0:
            check(f"one_negative_{n}",det(T).h<0)
            for label,row in (("rho",np.append(u,I(0))),("sigma",np.array([I(0)]*3+[I(1)]))):
                rows = [row]
                for _ in range(3):
                    rows.append(rows[-1]@T)
                q = det(np.array(rows))
                check(f"observable_{label}_{n}", q.sign()!=0)
                obs[label] = q.bounds()
            basis = np.array([np.append(u,I(0)),np.array([I(0)]*3+[I(1)])])
            small = (basis@B@basis.T)@(basis@X@basis.T)
            trace = small.trace()
            check(f"compression_{n}",trace.l>0 and det(small).l>0
                  and (trace**2-4*det(small)).l>0)
        if n==1:
            check("saddle", (u@X[:3,:3]@u).h<0)
        blocks[n] = dict(endpoints_millionths=points, signs=signs, readout=obs)
    star = [j for j in product(range(-1,2), repeat=3) if sum(i*i for i in j)==2]
    check("star", len(star)==12)
    check("growth_gap", -cuts[2][1]>-cuts[4][0]>0)
    check("hostile_soft", (6*h*Y+Z).h<F(1,10**10))
    independent = secondary.audit(params,theory,blocks)
    return dict(id="R-593",source_sha256=pins,contract_sha256=PIN,
                verifier_sha256=digest(Path(__file__)), secondary_sha256=digest(Path(secondary.__file__)),
                checks=checks,mu=w.bounds(),p=p.bounds(),r=r.bounds(),blocks={str(n):v for n,v in blocks.items()},
                independent=independent,scope="Finite symbol and observable checks; see note for nonlinear proof.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryGrowth.lean"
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
    print(f"GEO002: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

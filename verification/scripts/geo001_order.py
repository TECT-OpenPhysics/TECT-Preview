"""T-055-GEO-001: rational margins and algebra only; see R-592 for analysis."""

import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import sympy as s

import pah_v2_gd001_lean as harness

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo001.json"
CONTRACT = "strategy/physical-candidates/T-055-GEO-001-contract-v1.json"
PIN = "5b1b02a6c7d67870c44d764c7548ed68af04f132c74efbed3b2920bf54057d10"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay():
    def read(key):
        return json.loads((ROOT/key).read_text(encoding="utf-8"))

    checks = {}

    def check(name, valid):
        if not bool(valid):
            raise AssertionError(name)
        checks[name] = True

    check("contract", digest(ROOT/CONTRACT) == PIN)
    pins = read(CONTRACT)["source_sha256"]
    for name, pin in pins.items():
        check("source:"+name, digest(ROOT/name) == pin)

    def source(suffix):
        return read(next(p for p in pins if p.endswith(suffix)))

    model = source("/TECT-EXCH-001-contract-v1.json")
    P = source("/production_functional_manifest.json")["parameters"]
    side = int(model["scope"]["space"].split("side-")[1].split()[0])
    Y, Z, lam, gamma = (F(str(P[k])) for k in ("Y","Z","lambda","gamma"))
    e = F(model["model"]["inserted_parameters"]["epsilon"])
    c, S = gamma/6, -3*lam/(4*gamma)
    check("sector", S*side**3/2 == F(11008,27) and c == F(27,100))
    # Independent pi enclosure from Machin and alternating tails.
    def atan(q, n):
        return sum(F((-1)**j, (2*j+1)*q**(2*j+1)) for j in range(n))

    lo = 16*atan(5,10)-4*atan(239,5)
    hi = 16*atan(5,11)-4*atan(239,4)
    h, H = (2*lo/side)**2, (2*hi/side)**2
    check("convex_symbol", Y>0 and 5*Y*H < -Z < 7*Y*h)
    gaps = {2: h*(-Z-5*Y*H)/2, 4: h*(7*Y*h+Z)/2, 11: 4*h*(14*Y*h+Z)}
    check("shell_cost", min(gaps[2],gaps[4]) > F(11,10)*c*S**2)
    check("odd_cost", gaps[11] > 65*c*S**2)
    shell = [k for k in product(range(-1,2),repeat=3) if sum(j*j for j in k)==3]
    frequencies = {tuple(i-j for i,j in zip(p,q)) for p,q in product(shell, repeat=2)}
    check("support", len(shell)==8 and frequencies==set(product((-2,0,2),repeat=3)))
    # R-158 lambda_0 interval (inherited), intentionally widened.
    al, ah = (F(1,2)-v+3*lam**2/(16*gamma) for v in (F(".28812"), F(".28811")))
    check("a", F(".233")<al<ah<F(".234"))
    wl, wh = F(".025"), F(".027")
    a,w,p,r = s.symbols("a w p r")
    t = S-2*w**2

    def bulk(x,y):
        return c*x*(x-S)**2 + a*y**2+y**4/4-e*x*y

    f = bulk(t,w)
    D = f.diff(w)
    check("root_bracket", D.subs({a:ah,w:wl})<0<D.subs({a:al,w:wh}))
    check("monotone", 2*al>240*c*wh**4)
    trial = F(1,6250)
    check("trial", f.subs({a:ah,w:wl}) < -trial)
    L = c*(t-S)*(3*t-S)-e*w
    residual = bulk(p,r)-f-L*(p+2*r**2-S)-D*(r-w)
    form = c*(p-4*w**2)*(p-t)**2 - e*(p-t)*(r-w) + (a-2*L+(r**2+2*r*w+3*w**2)/4)*(r-w)**2
    check("tangent", s.expand(residual-form)==0)
    check("strict_reserve", 4*c*wh**2+e**2/(4*al) < c*(S-2*wh**2)/10)
    k = 5*e**2/(16*al)
    R = 5*(S*(k*S+k*k/(4*c))-trial)/al
    m0 = (S-2*R)/(S-2*wl**2)
    m = m0 - (F(".1")-F(".0975")*m0)/F("1.1")
    check("mass", R>0 and m>F(".992") and len(shell)*S/(S-2*wh**2)<9)
    b = F(1,10)
    check("mean_square", s.expand((p-b)*(p-1)**2-p*(p-1-b/2)**2-(b-b*b/4)*p+b)==0)
    beta, cost = F(11,10), F(65)
    phi = (F(3,4)*r**2-b)*(r**2-1)**2
    check("convexity", s.expand((phi+beta*r**2).diff(r,2)-F("22.5")*(r**2-F(32,75))**2)==F(1,250))
    check("tangent_slope", s.expand(phi.diff(r)-2*r*(r**2-1)*(F("2.25")*r**2-F(".95")))==0)
    check("small_shell", F("1.30")**2 < (cost-beta)*F(".05"))
    check("large_below_one", cost-4*b>0 and cost>F(".6")*16)
    check("large_middle", cost*F(".4")**2>F(".6")*16)
    check("large_ratio", s.expand((1+3*p/5)*(2+3*p/5)-(1+p/10)*(2+p))==3*p/5+13*p**2/50)
    check("large_harmonic", all(1/(F(".65")*(1+d/10)**2)+(2+d)**2/cost < F(5,3)
                                for d in (F(0),F(2))))
    # Independent angular check by Bernstein coefficients after bisection.
    q = p**2-9*p/8+F(3,8)-(1-p)**3/4
    for j in (0,1):
        expr = s.cancel((1+r)**3*q.subs(p, (j+r/(1+r))/2))
        check("angular_half_"+str(j), all(x>0 for x in s.Poly(expr,r).all_coeffs()))
    check("angular_upper", s.expand(p**2-9*p/8+F(3,8)-(p-F(9,16))**2)==F(15,256))
    threshold = F(".16")
    ratio = F(".008")/threshold
    upper = F(3,4)+2*ratio+ratio**2
    check("small_norm", len(frequencies)*threshold**2<upper**2)
    check("large_norm", F(".6")-F(".7")*upper>0)
    check("hostile_pointwise", ((p-b)*(p-1)**2).subs(p,0)<0)
    check("hostile_two_modes", len({tuple(2*i for i in n) for n in shell})==len(shell))
    bounds = dict(mean_lower=str(m), odd_cost_lower=str(gaps[11]/(c*S**2)),
                  angular_ratio=str(upper), margin=str(F(".6")-F(".7")*upper))
    return dict(id="R-592", contract_sha256=PIN, source_sha256=pins,
                verifier_sha256=digest(Path(__file__)), checks=checks, bounds=bounds,
                scope="Exact subchecks, not mechanization of the analytic proof.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryOrder.lean"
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
    print(f"GEO001: PASS ({len(report['checks'])} exact checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

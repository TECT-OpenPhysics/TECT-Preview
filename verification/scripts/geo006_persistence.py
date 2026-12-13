"""GEO006: outward rational checks for the R-596 full-density persistence theorem."""
import argparse
from fractions import Fraction as F
import json
from math import factorial
from pathlib import Path

import numpy as np

from geo002_growth import I, digest, harness
from geo004_robustness import axis, det, isolate
import geo006_independent as independent

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-006-contract-v1.json"
PIN = "de3abb46d29662a9c9c47262e072b3cade9c91098d4e960d9ff86f2b326d317a"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo006.json"


def blocks(params, theory, check):
    """Reduced real blocks (R-593), not the angular audit's scalar differentiation."""
    val = lambda key: F(str(params[key]))
    R, lam, gam, lock = map(val, ("r", "lambda", "gamma", "k_lock"))
    diag = [F(str(x))+lock for x in params["family_masses"]]
    e = F(theory["model"]["inserted_parameters"]["epsilon"])
    s = -3*lam/(4*gam)
    E, E4 = axis(3), axis(4)
    mass = np.diag(diag)-lock/3
    m = isolate(lambda v: det(mass-E*v), ".02811617233511", ".02811617233512", 95)
    u = np.array([I(1)/(x-m) for x in diag])
    u = u/(u@u).sqrt()

    def mu(y):
        p = s-2*y*y
        return R+m+lam*p+gam*p*p-2*e*y

    r = isolate(lambda y: (1+y*y-2*mu(y))*y-e*(s-2*y*y),
                ".1175720768512", ".1175720768514", 92)
    p = s-2*r*r
    a, b = val("alpha_X"), val("beta_X")
    den = val("M_X")**2+val("classii_mass_regularizer")
    j, z, w = val("cJJ")*a*a/den, val("cJK")*a*b/den, val("cKK")*b*b/den
    P = np.diag([1, 1, 0]).astype(object)
    D = E-np.outer(u, u)*(p/(p+val("rho_regularizer")))
    v = np.array([-u[1], u[0], I(0)])
    Cx = (P*j+(P@D+D@P)*z+(D@P@D)*w)*(u@P@u)
    Cy = np.outer(v, v)*(j+2*z+w)

    def atan(q, n):
        return sum(F((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(n))
    pi = 16*I(atan(5, 30), atan(5, 31))-4*I(atan(239, 10), atan(239, 11))

    def shell(n):
        k = n*(2*pi/val("Lx"))**2
        base = mass+E*(k*(val("Z")+k*val("Y"))-m)

        def block(core, chi):
            A = E4.copy()
            A[:3, :3] = base+core
            A[3, :3] = A[:3, 3] = u*(-2*e*p.sqrt())
            A[3, 3] = chi
            return A

        X = block(Cx*(4*p*k)+np.outer(u, u)*(2*p*(lam+2*gam*p)), 1+3*r*r-2*mu(r))
        Y = block(Cy*(4*p*k)+E*(4*e*r), 1+r*r-2*mu(r))
        return Y@X, Y

    rates = []
    for n, lo, hi in [(2, ".000200", ".000201"), (4, ".000193", ".000195")]:
        B, _ = shell(n)
        rates.append(isolate(lambda x: det(B+E4*x), lo, hi, 85).sqrt())
    B, Y = shell(8)
    # Isolation boxes, verified by signs and degree, never substituted for roots.
    boxes = [(".009", ".010"), (".1815", ".182"), (".290", ".291"), (".330", ".331")]
    roots = [isolate(lambda x: det(B-E4*x), lo, hi, 80) for lo, hi in boxes]
    check("ordered", all(x.h < y.l for x, y in zip(roots, roots[1:])))
    e0 = np.append(u, I(0))
    modes = []
    for i, x in enumerate(roots):
        vector = Y@e0
        for j, y in enumerate(roots):
            if i != j:
                vector = ((B-E4*y)@vector)/(x-y)
        omega = x.sqrt()
        modes.append((omega, (e0@vector)/omega))
    check("positive", all(a.l > 0 for _, a in modes))
    check("spectral_sum", (sum(a*w for w, a in modes)-e0@Y@e0).l <= 0 <=
          (sum(a*w for w, a in modes)-e0@Y@e0).h)
    return pi, rates, modes


def series(x, sine=False):
    """Taylor at x/64 with rigorous error, then six doublings."""
    z = x/64
    assert -1 <= z.l <= z.h <= 1
    n = 30
    err = F(3, factorial(n+1))
    def poly(kind):
        ans = I(0)
        for k in range(n, -1, -1):
            coeff = 1 if kind == "exp" else ([0, 1, 0, -1] if kind == "sin" else [1, 0, -1, 0])[k%4]
            ans = ans*z+F(coeff, factorial(k))
        return ans+I(-err, err)
    if sine:
        s, c = poly("sin"), poly("cos")
        for _ in range(6):
            s, c = 2*s*c, c*c-s*s
        return s
    y = poly("exp")
    for _ in range(6):
        y = y*y
    return y


def replay():
    if not __debug__:
        raise RuntimeError("Run without -O: the pinned interval primitives require assertions")
    checks = {}
    def check(name, ok):
        if not ok or name in checks:
            raise AssertionError(name)
        checks[name] = True
    def read(path):
        return json.loads((ROOT/path).read_text(encoding="utf8"))

    check("contract", digest(ROOT/CONTRACT)==PIN)
    contract = read(CONTRACT)
    pins = contract["source_sha256"]
    for path, sha in pins.items():
        check("hash:"+path, digest(ROOT/path)==sha)
    def source(suffix):
        return read(next(key for key in pins if key.endswith(suffix)))

    P = source("/production_functional_manifest.json")["parameters"]
    theory = source("/TECT-EXCH-001-contract-v1.json")
    params = contract["inputs"]
    prior = source("/2026-12-13-geo005.json")["enclosures"]
    values = {k:I(*prior[k]) for k in ("correction","pairing","energy","bound2")}
    a = I(params["share_squared"]).sqrt()
    beta, eta, d = (I(params[key]) for key in ("beta","eta","d"))
    check("preparation", params == dict(beta="39/1000",eta="1/200",d="1/2",share_squared="1/2"))
    c = ((1-d*d)/2).sqrt()
    alpha = (1-2*beta*beta).sqrt()
    root = I(2).sqrt()
    z = values["correction"]/a
    pi, (g, slow), modes = blocks(P, theory, check)
    loglo = 2*sum(F(1, (2*i+1)*3**(2*i+1)) for i in range(45))
    T = I(loglo, loglo+F(9,4*3**91))/g
    h = series(T*slow)
    values.update(T=T, h=h, slow=slow)

    def signal(t):
        return sum(a0*series(w*t, True) for w, a0 in modes)

    scale = 2*eta/a
    A, B = (c-d)/scale, 2*root*beta/scale
    def bias(t):
        v = series(slow*t)
        return A*series(g*t)-B*((1-z)*v+z/v)

    def box(key, v, lo, hi):
        check(key, F(lo)<v.l<=v.h<F(hi))

    w, amp = modes[1]
    tail = sum(y for x,y in modes)-amp
    speed = sum(x*y for x,y in modes)-amp*w
    box("omega", w, ".426", ".427")
    box("amplitude", amp, ".95", ".96")
    box("tail", tail, 0, ".024")
    box("speed", speed, 0, ".004")
    check("bias_positive", z.l>0 and g.l>slow.h>0 and (A-B).l>F(".145"))
    bt = bias(T)
    box("bias_end", bt, ".46", ".48")
    upper = (g-slow)*A*2+slow*bt+2*B*slow*z
    box("bias_speed", upper, 0, ".011")
    cut = I(3)/5
    check("negative_arc",(A-B-tail).l>0)
    check("positive_arc",(amp*cut-tail-bt).l>0)
    check("simple", (amp*w*(1-cut**2).sqrt()-speed-upper).l>F(".30"))
    turns = int((w*T/(2*pi)).l)
    residual = w*T-2*turns*pi
    box("phase_remainder",residual,"1.9","2.1")
    check("end_in_core", (2*pi/3-residual).l>0 and (residual-pi/3).l>0)
    check("turn_count",turns==3)
    values["response"] = signal(T)
    second = independent.audit(P, theory, params)
    # Independent guesses ONLY propose isolating boxes. Prove signs anew.
    n = 2*turns+1
    times = []
    for j in range(n):
        key = "zero_"+str(j)
        guess = F(second[key])
        radix = 10**9
        left = F((guess*radix).__floor__(),radix)
        right = left+F(1,radix)
        check("order:"+key, (times[-1].h if times else 0)<left<right<T.l)
        for label, t, sgn in (("left",left,-1), ("right",right,1)):
            check(label+":"+key,(signal(I(t))-bias(I(t))).sign()==sgn*(-1)**j)
        values[key] = I(left, right)
        times.append(values[key])
    times.append(T)
    durations = [b-a0 for a0,b in zip(times[::2], times[1::2])]
    covered = sum(durations)/T
    box("time_fraction", covered, ".453", ".455")

    # Uniform spatial inequalities and normalized minimum on the four cores.
    qlo = root*(1-z)*h/2
    mmax = eta*values["bound2"].sqrt()/(2*a)
    box("qlo", qlo, "1.39", "1.4")
    box("mmax", mmax, 0, ".0036")
    check("cap", (d+2*root*beta+mmax).h<F(".615"))
    check("pass", (qlo*alpha-c*c/(d+2*qlo*beta)-mmax).l>F(".74"))
    check("D", (-2*d+4*root*beta+40*mmax).h<F("-.6"))
    check("h_lower", (2*d+4*qlo*beta-40*mmax).l>1)
    ceiling = F("1.38")  # tested curvature envelope
    check("h_upper", (2*d+4*root*beta+40*mmax).h<ceiling)
    check("before_birth", (d-c+2*root*beta).h<0)
    margin = amp*I(3).sqrt()/2-tail-bt
    core_floor = a*(scale*margin)**2/(ceiling/2)
    check("core_prominence", core_floor.l>F(".000019"))
    check("core_duration", ((residual-pi/3)/w).l>2)
    check("complete_core_duration", (pi/(3*w)).l>2)

    q = root*((1-z)*h+z/h)/2
    m = eta*values["response"]/(4*a)
    M = d-c+2*q*beta+4*m
    C = d+2*q*beta+20*m
    radius = isolate(lambda r:r*(C-24*m*r+8*m*r*r)-M,0,1,80)
    gap = radius**2*(C-32*m*radius+12*m*radius**2)
    values.update(radius=radius, prominence=4*a*gap)
    box("gap_endpoint", values["prominence"], ".00002996", ".00002997")
    check("not_single_axis", (M*M/(4*(q*beta+2*m))-gap).l>0)
    check("same_observables",set(values)==set(second))
    for key, x in values.items():
        v = F(second[key])
        pad = F(1,10**25)
        check("secondary:"+key, x.l-pad<v<x.h+pad and x.h-x.l<F(1,10**8))
    return dict(id="R-597", source_sha256=pins, contract_sha256=PIN,
                verifier_sha256=digest(Path(__file__)), secondary_sha256=digest(Path(independent.__file__)),
                modes=[[x.bounds(),y.bounds()] for x,y in modes], fast=g.bounds(),
                enclosures={k:v.bounds() for k,v in values.items()}, independent=second,
                checks=checks, core_floor=core_floor.bounds(), time_fraction=covered.bounds(),
                observed_durations=[x.bounds() for x in durations],
                scope="Leading constants. Analytic transfer for each fixed cutoff; last interval right censored.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryPersistence.lean"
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
    print(f"GEO006: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

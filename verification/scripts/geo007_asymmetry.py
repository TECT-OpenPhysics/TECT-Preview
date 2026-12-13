"""GEO007: rational shell-1 visibility and R-597 recurrence margins."""
import argparse
from fractions import Fraction as F
import json
from itertools import permutations, product
from pathlib import Path

import numpy as np

from geo002_growth import I, digest, harness
from geo004_robustness import axis, det, isolate
import geo006_persistence as parent
import geo007_independent as independent

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-007-contract-v1.json"
PIN = "a20fd7e6a09289f0c3199c9c80979b6596282d16c53a4ac5d7cd7c2f1bf7736e"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-geo007.json"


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

    B, Y = shell(1)
    row = np.append(u, I(0))
    stack = [row]
    for _ in range(3):
        stack.append(stack[-1]@B)
    visible = det(np.array(stack))
    check("observable", visible.sign() in (-1, 1))
    eig = isolate(lambda x: det(B-E4*x), 0, ".002", 81)
    check("slow_oscillator", 0 < eig.l <= eig.h < F(".002"))
    return eig.sqrt(), visible, pi


def replay():
    if not __debug__:
        raise RuntimeError("Run without -O: interval primitives use assertions")
    checks = {}
    def check(key, ok):
        if not ok or key in checks:
            raise AssertionError(key)
        checks[key] = True
    def read(p):
        return json.loads((ROOT/p).read_text(encoding="utf8"))
    check("contract", digest(ROOT/CONTRACT) == PIN)
    pins = read(CONTRACT)["source_sha256"]
    for path, sha in pins.items():
        check("hash:"+path, digest(ROOT/path)==sha)
    def source(suffix):
        return read(next(key for key in pins if key.endswith(suffix)))

    prior = source("/2026-12-13-geo006.json")
    prior.pop("partial_lean")
    check("replay_parent", parent.replay()==prior)
    P = source("/production_functional_manifest.json")["parameters"]
    theory = source("/TECT-EXCH-001-contract-v1.json")
    omega, visible, pi = blocks(P,theory,check)
    T = I(*prior["enclosures"]["T"])
    half = omega*T/2
    check("one_sign", (pi/2-half).l>0)
    minimum = parent.series(pi/2-half,True)
    check("density_visible", minimum.l>F(".39"))
    other = independent.audit(P,theory,prior["independent"]["T"])
    for name,x in [("omega",omega),("endpoint",minimum)]:
        v = F(other[name])
        check("independent:"+name, max(abs(v-x.l),abs(v-x.h))<F(1,10**19))

    # Use unperturbed, delta-normalized height units. The perturbation
    # cap below is a sufficient error budget, never a peak threshold.
    floor = I(*prior["core_floor"])
    budget = F(1,10**6)
    check("path_and_peak", (floor-2*budget).l>F(".000019"))
    w = I(*prior["modes"][1][0])
    turns = int((w*T/(2*pi)).l)
    check("episodes", turns==3)
    arcs = []
    for n in range(turns+1):
        start = (2*n*pi+pi/3)/w
        stop = (2*n*pi+2*pi/3)/w
        if n==turns:
            check("censored", T.h<stop.l)
            stop = T
        check("duration:"+str(n), (stop-start).l>2)
        arcs.append((start,stop))
    roots = [I(*prior["enclosures"]["zero_"+str(j)]) for j in range(2*turns+1)]
    for j,(a,b) in enumerate(arcs):
        check("inside:"+str(j),roots[2*j].h<a.l and (j==turns or b.h<roots[2*j+1].l))
        if j<turns:
            lo,hi = (2*j+1)*pi/w, (2*j+2)*pi/w
            check("negative:"+str(j), roots[2*j+1].h<lo.l<hi.h<roots[2*j+2].l)
    check("initial_gap", roots[0].l>0)

    # Squared first-axis amplitudes up to common scale and the signs of
    # the translation-invariant imaginary bispectra (positive sine phase).
    weights = (1,2,3)
    labels = [(i*i, 1) for i in weights]
    stabilizers = []
    for p in permutations(range(3)):
        for s in product((-1,1),repeat=3):
            moved = [(weights[j]**2, s[i]) for i,j in enumerate(p)]
            if moved==labels:
                stabilizers.append((p,s))
    check("trivial_linear_part", stabilizers==[((0,1,2),(1,1,1))])
    check("split_sign", all((minimum*i).l>0 for i in weights[1:]))
    return dict(id="R-598", source_sha256=pins, contract_sha256=PIN, checks=checks,
                verifier_sha256=digest(Path(__file__)), secondary_sha256=digest(Path(independent.__file__)),
                omega=omega.bounds(), visibility_determinant=visible.bounds(), endpoint=minimum.bounds(),
                independent=other, guaranteed_windows=[[x.bounds(),y.bounds()] for x,y in arcs],
                floor_after_budget=(floor-2*budget).bounds(),
                scope="Leading mode, open transfer margins and algebra. The proof, not sampling, handles asymmetric paths.")


def kernel(cache):
    harness.SOURCE = ROOT / "verification/lean/Tect/GeometryAsymmetry.lean"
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
    print(f"GEO007: PASS ({len(report['checks'])} checks; "
          f"partial Lean {'executed' if args.lean_cache else 'not rerun'})")

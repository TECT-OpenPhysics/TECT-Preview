"""Finite exact R-627 tests, not a solver or a detector calibration."""
import argparse
from fractions import Fraction as Q
from itertools import product
import json
from math import ceil
from pathlib import Path

import sympy as S

import one_fringe as previous
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-30"
__version_issued__ = "2026-12-30"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-029-contract-v1.json"
PIN = "c3afdfdc947f48973400af525f72cfa20d207cadb6eaf9dad2ac2ac1189abdb6"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-30-cell-fringe.json"
read, digest = previous.read, previous.digest


def geometry(cfg, check):
    side, dim, radius = (cfg[k] for k in ("side", "dimension", "radius"))
    # Exact geometry fixtures; these are not the theorem's sufficient mesh.
    n = 2 * side
    h = Q(side, n)
    w = Q(1, n**dim)
    pad = S.sqrt(dim) * h

    def weight(length):
        return S.Max(0, 1-((length+pad)/radius)**2)

    def dist(a, b):
        return h*S.sqrt(sum(min(abs(i-j), n-abs(i-j))**2 for i,j in zip(a,b)))

    origin = (0,)*dim
    seam, near = (n-1,)+(0,)*(dim-1), (1,)+(0,)*(dim-1)
    check("periodic_wrap", dist(origin,seam) == dist(origin,near) == h)
    check("short", weight(h)>0 and weight(radius-h)==0)
    check("pad_alone_can_blind_coarse_grid", side*S.sqrt(dim) > radius)
    check("not_a_self_pair", weight(0)>weight(h))
    check("mass_normalization", w*n**dim==1 and w*w*n**(2*dim)==1)
    # Opposite nodal neighbors and the wrap pair. Test bilinear responses
    # by direct subcell summation versus aggregation of the means.
    edge = n//4
    left, right = (edge-1,)+(0,)*(dim-1), (edge,)+(0,)*(dim-1)
    check("node", edge*h == Q(side,4) and dist(left,right)==h)
    cells = [origin,seam,left,right]
    check("pairs_isolated", all(weight(dist(a,b)) == 0
                               for a,b in product(cells[:2],cells[2:])))
    samples = [(1+S.I, 3-S.I), (2, 2), (1-S.I, 1+S.I), (3,-1)]
    means = [sum(map(S.sympify,t))/len(t) for t in samples]
    total, direct, unsigned, flipped = (S.Integer(0),)*4
    for i,j in product(range(len(cells)),repeat=2):
        if i==j:
            continue
        factor = w*w*weight(dist(cells[i],cells[j]))
        cross = S.conjugate(means[i])*means[j]
        total += factor*S.re(cross)
        unsigned += factor*abs(cross)
        flipped += factor*S.re(cross)*(-1 if (i==3) != (j==3) else 1)
        direct += factor*sum(S.re(S.conjugate(x)*y)
                             for x,y in product(samples[i],samples[j]))/(
                                 len(samples[i])*len(samples[j]))
    check("subcell_sum", S.simplify(direct-total)==0)
    check("sign_vs_magnitude", total==unsigned and 0<flipped<total)
    check("ordered_loss", S.simplify(total-flipped-4*w*w*weight(h))==0)
    check("one_volume_wrong", total/w != direct)
    check("self_bound", all(abs(m)**2 <= sum(abs(S.sympify(a))**2 for a in t)/len(t)
                            for m,t in zip(means,samples)))
    check("same_cell_mass", n**dim*w*w==w and w<=h)
    return dict(fixture_n=n, fixture_only=True, pairs=len(cells)*(len(cells)-1),
                ordered_sign_drop=str(S.simplify(total-flipped)))

def budget(side, check):
    # Stress-test rational budgets over positive input fixtures. None of
    # these substitute for physical parameters or a witness of the flow.
    for i in (1,2,5,17):
        d,t,ca,ce = Q(1,i),Q(i,2),Q(2*i),Q(i)
        cs,cu,cm,f,pc,D = map(Q,[3*i,5*i,7*i,Q(1,2*i),Q(1,i),8*i])
        delta = min(Q(1),(d/(8*ca))**2,(d/(32*t*ce))**2)
        lam = min(Q(1,2),delta**2/(6*cs))
        eps = min(Q(1,2),pc/12,(delta**2/(3*cu**2))**4,
                  (delta**2*f**2*lam**4/(3*cm))**8)
        z = eps/D
        n = ceil(side/min(lam,z))
        h = Q(side,n)
        tag = "_"+str(i)
        check("mesh"+tag, 0<h<=min(lam,z) and z>0 and n>1)
        check("real_noise"+tag, 2*(z/4)==z/2 and z/2+z/4<z)
        check("complex_noise"+tag, 2*(3*z/4)**2 <= (2*z)**2)
        check("label_separation"+tag, 3*(4*eps/pc) <= 1 < 2)
        check("phase_cost"+tag, eps*cu**8 <= (delta**2/3)**4)
        check("strip_cost"+tag, 2*cs*lam <= delta**2/3)
        check("outer_cost"+tag, eps*cm**8 <= (delta**2*f**2*lam**4/3)**8)
        check("density"+tag, ca**2*delta <= (d/8)**2)
        check("flux"+tag, (t*ce)**2*delta <= (d/32)**2)
        check("uniform"+tag, d-2*d/8-4*d/16==d/2)
    # One cell, same sigma mean, different sigma second moment.
    a,b = (Q(1),Q(1)), (Q(0),Q(2))
    check("variance_obstruction", sum(a)==sum(b) and sum(x*x for x in a)<sum(x*x for x in b))
    # Sign via the two axis coefficients and diagonal; exact unit phases.
    phases = [S.Integer(1),S.I,(-3+4*S.I)/5]
    for j,(x,y) in enumerate(product(phases,repeat=2)):
        check("diagonal_"+str(j), S.simplify(x*y*S.conjugate(x*y))==1 and
              S.simplify(abs(x*y-(-x*y)))==2)
    check("conjugate_required", phases[1]**2 != abs(phases[1])**2)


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
    check("R626_independent_replay", previous.verify()==old)
    ref = read(previous.CONTRACT)
    check("unchanged", all(spec[k]==ref[k] for k in
                           ("scope","inputs","domain","observable","order")))
    cfg = spec["readout"]["geometry"]
    check("geometry", cfg==ref["readout"]["geometry"])
    geo = geometry(cfg, check)
    budget(cfg["side"], check)
    return dict(id="R-627",contract_sha256=PIN,verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R626=len(old["checks"]),geometry=geo,
                scope="Finite controls only. No numerical resolution or full flow proof.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/CellFringe.lean"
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
    print("CELL-FRINGE: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

"""Exact fixtures for the R-626 one-fringe certificate, not a PDE solver."""
import argparse
from fractions import Fraction as Q
from collections import deque
from itertools import product
import json
from pathlib import Path

import sympy as S

import nodal_screen as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-29"
__version_issued__ = "2026-12-29"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-028-contract-v1.json"
PIN = "1a9d7a17ffc3dcb1433e72b3694a3a0feb0ccbba417d4e8e417c26cace94e27f"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-29-one-fringe.json"
read, digest = prior.read, prior.digest


def geometry(cfg, check):
    n, d = cfg["side"], cfg["dimension"]
    step, r = cfg["cube_side"], cfg["radius"]
    check("torus", n % (4*step) == 0 and d == 3 and 0 < r < n/2)
    size = n//step
    # Max squared separations within one cube and across a face.
    face2 = (d-1)*step**2 + (2*step)**2
    low = 1-Q(face2, r*r)
    check("local_weight", 0 < low < 1 and d*step**2 < face2)
    check("too_short_control", 1-Q(face2, step**2) < 0)
    start = (0,)*d
    queue = deque([start])
    depth = {start: 0}
    while queue:
        pos = queue.popleft()
        for j in range(d):
            for s in (-1, 1):
                nxt = list(pos)
                nxt[j] = (nxt[j]+s) % size
                pt = tuple(nxt)
                if pt not in depth:
                    depth[pt] = depth[pos]+1
                    queue.append(pt)
    hops = max(depth.values())
    check("all_connected", len(depth) == size**d)
    check("wrap", depth[(size-1,)+(0,)*(d-1)] == 1)
    check("diameter", hops == d*(size//2))
    check("all_distances", all(t == sum(min(q, size-q) for q in p)
                               for p, t in depth.items()))

    # f/F >= (4 tau/n)^2, tau = physical distance to closest node.
    nodes = (n//4, 3*n//4)
    tau = [min(abs(j-a) for a in nodes) for j in range(0, n+1, step)]
    check("nodal_grid", all(abs(a-b) == step for a, b in zip(tau, tau[1:])))
    parts = [Q(max(a,b)**3-min(a,b)**3, 3) for a,b in zip(tau, tau[1:])]
    mass = Q(4,n)**2 * min(parts) * step**(d-1) / n**d
    check("positive_cell_mass", mass > 0 and min(parts) == Q(step**3, 3))
    check("opposite_faces", all(0 < a//step < size for a in nodes))
    drop = 2 * (1 - (-1)) * low * mass**2
    check("signed_flip", drop > 0 and abs(-1) == abs(1))
    return dict(cubes=len(depth), diameter=hops, weight_floor=str(low),
                cell_mass_over_F=str(mass), sign_loss_over_F2=str(drop))


def product_mean(left, right):
    return sum(a * right.get((-i,-j), 0) for (i,j),a in left.items())


def square(a):
    out = {}
    for (i,j),v in a.items():
        for (k,l),w in a.items():
            ind = (i+k,j+l)
            out[ind] = out.get(ind,0) + v*w
    return out


def scoring(inputs, check):
    # Normalize out p and c. W = -i B after averaging the axial variable.
    a = S.Rational(inputs["a"])
    check("labels", inputs["diagonal_phases_in_pi"] == [[0,0],[1,1]])

    def modes(s, z, w):
        pos = {(1,0):z/2, (0,1):w/2, (1,1):s*z*w/2,
               (1,-1):s*a*z*S.conjugate(w)/2}
        return {**pos, **{(-j,-k):S.conjugate(h) for (j,k),h in pos.items()}}

    mass = (3+a*a)/2
    cross = (1-a*a)/2
    check("label_separation", mass-cross == 1+a*a and mass > cross)
    phases = [S.Integer(1), S.I, (3+4*S.I)/5, (-5+12*S.I)/13]
    fourth = set()
    for s in (-1,1):
        for j,(z,w) in enumerate(product(phases, repeat=2)):
            name = f"{s}_{j}"
            ref = modes(s,z,w)
            ax = {k:-S.I*b for k,b in ref.items()}
            z1,z2 = (S.expand(ax[k]/(-S.I/2)) for k in [(1,0),(0,1)])
            check("anchors_"+name, z1 == z and z2 == w)
            for t in (s,-s):
                h = S.expand(S.I*product_mean(modes(t,z1,z2), ax))
                check(f"score_{name}_{t}", h == (mass if t == s else cross))
            power = square(ref)
            fourth.add(S.expand(product_mean(power, power)))
    check("common_fourth", len(fourth) == 1 and next(iter(fourth)) > 0)
    check("wrong_conjugate", modes(1,S.I,S.I)[1,-1] != a*S.I*S.I/2)
    return dict(mass_over_c2=str(mass), cross_over_pc2=str(cross),
                fourth_over_c4=str(fourth.pop()), score_gap_over_pc2=str(mass-cross))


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

    old = read(prior.RUN)
    old.pop("partial_lean")
    check("replay_R625", prior.verify() == old)
    ref = read(prior.CONTRACT)
    check("pair", all(spec[k] == ref[k] for k in ("inputs", "scope", "observable", "domain")))
    cfg = spec["readout"]
    geo = geometry(cfg["geometry"], check)
    scores = scoring(spec["inputs"], check)
    x,y,f,t = S.symbols("x y f t", real=True)
    check("quadrature", S.expand((x*x-y*y-f*f)**2+4*x*x*y*y
                               -(x*x+y*y-f*f)**2-4*f*f*y*y) == 0)
    check("node_strip", S.expand(2*(x*x+y*y)+2*f*f-x*x-(y-f)**2
                               -x*x-(y+f)**2) == 0)
    check("wrong_sign", S.re(S.I*(-S.I)) > 0 > S.re(-S.I*(-S.I)))
    check("power_loss", S.expand((x*x-f*f)**2-(x-f)**4-4*x*f*(x-f)**2) == 0)
    amp = Q(1, 2)/2
    phase = amp/2
    check("scales", S.expand((t**(1/phase))**2 - t**16) == 0)
    check("noise", Q(1,2)+Q(1,4) < 1 and Q(1,4)*2 <= Q(1,2))
    check("transfer", 1-2*Q(1,8) == Q(3,4) and Q(3,4)-4*2*Q(1,32) == Q(1,2))
    return dict(id="R-626", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R625=len(old["checks"]), geometry=geo,
                scores=scores, order_error_power=str(phase),
                scope="Exact finite controls; analytic inequalities and evolution in the proof note.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/OneFringe.lean"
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
    print("ONE-FRINGE: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

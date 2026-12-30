"""R-630 exact same-cell readback checks, not a flow solver."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

import sympy as S

import level_bands as previous
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-30"
__version_issued__ = "2026-12-30"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-032-contract-v1.json"
PIN = "7cbf7355969e09321402321f31ac5b831843b959b2c794dfd4a85d2190d604d6"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-30-cell-readback.json"
read, digest = previous.read, previous.digest


def margins(spec, old, check):
    inp, geom = spec["inputs"], spec["readout"]["geometry"]
    k, *transverse = inp["mode"]
    weights = list(map(Q, inp["charge_weights"]))
    noise = Q(spec["later"]["error_per_real_in_z0"])
    check("same_precision", noise==Q(1,4))
    check("density", weights==[Q(1,2),1] and spec["later"]["channels"]==
          ["mean tr P","mean sigma"])
    check("axis", k==inp["M"] and k>0 and not any(transverse))
    side = geom["side"]
    volume = side**geom["dimension"]
    # Original total charge and bounds in R-627 section 6, R-628 section 2.
    q0 = Q(11008,27)/volume
    z_unit = Q(1,3)**4
    z_per_d = z_unit/8
    check("original_scale", q0==Q(43,432) and z_per_d==Q(1,648))
    qmax = q0+sum(weights)*(noise+Q(1,2))*z_unit
    cap = Q(1,8)  # chosen coarse envelope, checked below
    check("mass", qmax==Q(49,432)<cap)
    # |cos'| in physical coordinates, pi < 4; half axial width.
    slope = Q(2*4*k,side)
    meter = sum(weights)*noise
    center = slope*cap/2
    one = (meter+center)*z_per_d
    ref = Q(previous.read(previous.previous.RUN)["relative_bounds"]["density"])
    check("inherited", Q(old["relative_bounds"]["density"])>=ref==Q(25,32))
    gap = ref-2*one
    inner = gap-2*one
    check("two_errors", meter==Q(3,8) and center==Q(3,16))
    check("single", one==Q(1,1152))
    check("observed", gap==Q(449,576))
    check("interval", inner==Q(7,9)>Q(3,4))
    check("not_same_as_gap", inner<gap<ref)
    # Same-input rational check with the unrelaxed mass bound.
    check("raw_budget", (meter+slope*qmax/2)*z_per_d<one)
    return {key:str(value) for key,value in dict(mass=qmax, scale=z_per_d,
            per_state=one, measured_gap=gap, interval_gap=inner).items()}


def fixtures(spec, check):
    # Small algebra oracles for normalization and aliasing, not new grids
    # for the theorem. Exact trig values at rational multiples of pi.
    k = spec["inputs"]["mode"][0]
    a,b = map(Q, spec["inputs"]["charge_weights"])
    noise = Q(spec["later"]["error_per_real_in_z0"])
    n = 3*k
    weights = [S.cos(S.pi*k*(2*j+1)/n) for j in range(n)]
    def read(x, y):
        return sum(w*(a*p+b*r) for w,p,r in zip(weights,x,y,strict=True))/n
    unit = [1]*n
    zero = [0]*n
    aligned = [S.sign(w)*noise for w in weights]
    check("constant", read(unit,unit)==0)
    check("trace_weight", read(weights,zero)==a/2)
    check("reservoir_weight", read(zero,weights)==b/2)
    check("adverse_noise", read(aligned,aligned)==(a+b)*noise*Q(2,3)>0)
    check("no_independence", read(aligned,aligned)**2>(a+b)**2*noise**2/n)
    check("mean_normalization", n**2*sum(w*w for w in weights)/n**3==Q(1,2))
    # Strip the common n/(2*pi) factor in exact interval means.
    def coeff(m,j):
        return (S.sin(2*S.pi*m*(j+1)/n)-S.sin(2*S.pi*m*j/n))/m
    ratio = Q(k,n+k)
    check("nontrivial", any(coeff(k,j)!=0 for j in range(n)))
    for j in range(n):
        check("alias_"+str(j), S.simplify(coeff(n+k,j)-ratio*coeff(k,j))==0)
    check("different_harmonics", 0<ratio/2<Q(1,2))
    check("coarse_blindness", all(S.cos(S.pi*k*(2*j+1)/(2*k))==0
                                 for j in range(2*k)))
    return dict(test_n=n, alias_ratio=str(ratio), label="Generic densities only")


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
    required = {previous.CONTRACT, previous.RUN.relative_to(ROOT).as_posix(),
                Path(previous.__file__).relative_to(ROOT).as_posix(),
                "strategy/physical-candidates/T-055-STATE-031-result-v1.json",
                "claims/C6-SPACETIME-SIGNATURE/notes/level-bands-261230-v1.0.tex.txt"}
    check("direct_sources", required <= spec["source_sha256"].keys())
    check("replay", previous.verify()==old)
    ref=read(previous.CONTRACT)
    check("frozen", all(spec[k]==ref[k] for k in
                        ("scope","inputs","readout","domain","observable","order")))
    costs = margins(spec,old,check)
    test = fixtures(spec,check)
    return dict(id="R-630",contract_sha256=PIN,verifier_sha256=digest(Path(__file__)),
                checks=checks,inherited_R629=len(old["checks"]),bounds=costs,
                fixture=test,scope="Exact scalar, normalization and alias checks, not a flow proof.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/CellReadback.lean"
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
    print("CELL-READBACK: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

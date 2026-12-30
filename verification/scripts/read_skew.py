"""R-631 exact timing and projected-gradient checks, not a flow solver."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

import sympy as S

import cell_readback as previous
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-30"
__version_issued__ = "2026-12-30"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-033-contract-v1.json"
PIN = "9a93be0249dbfa07d36dd6fee527bdceb4b82e37b34ebbd423493ff2c0753d62"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-30-read-skew.json"
read, digest = previous.read, previous.digest


def margins(spec, old, check):
    # R-630 bounds and R-629 true gap; d is the unit in this calculation.
    bounds = old["bounds"]
    e = Q(bounds["per_state"])
    gap = Q(bounds["measured_gap"])+2*e
    target = Q(spec["timing"]["target"])
    slack = Q(bounds["interval_gap"])-target
    loss = slack/2
    check("readback", gap-4*e == Q(bounds["interval_gap"]))
    check("positive_slack", slack > 0 and loss == Q(1,72))
    actual = gap-loss
    noisy = actual-2*e
    enclosed = noisy-2*e
    nominal = enclosed-loss
    check("actual", actual == Q(221,288))
    check("noisy", noisy == Q(49,64))
    check("enclosed", enclosed == Q(55,72))
    check("nominal", nominal == target == Q(3,4))
    check("cost_order", actual > noisy > enclosed > nominal > 0)
    # Taking both independent radii equal to the paired budget
    # is not licensed by this proof. This is NOT an overlap.
    check("extra_cost", gap-4*e-4*loss < target)
    # A too-loose cost budget cannot force intersection.
    check("failed_estimate_only", gap-4*e-gap < 0 < gap-4*e)
    # Endpoint and time-cap branches. Synthetic units, not EXCH states.
    for j, (T,d,L) in enumerate([(Q(1),Q(1),Q(2)),(loss,Q(1),Q(1))]):
        delta = min(T/2,loss*d/L)
        check(f"branch_{j}", delta == (loss*d/L,T/2)[j])
        for k,t in enumerate((T/2,T)):
            for i,r in enumerate((0,delta/2,delta)):
                s,u = t-r,t+(delta-r)
                check(f"ends_{j}_{k}_{i}", s>=0 and abs(s-t)+abs(u-t)==delta
                      and abs(u-s)==delta and L*delta<=loss*d)
    return dict(unit="d", loss=str(loss), actual=str(actual), noisy=str(noisy),
                interval=str(enclosed), nominal=str(nominal))


def fixtures(spec,check):
    m = spec["inputs"]["mode"][0]
    side = spec["readout"]["geometry"]["side"]
    a,b = map(Q,spec["inputs"]["charge_weights"])
    check("direction", spec["inputs"]["mode"]==[6,0,0])
    check("gradient_factors", (2*a,2*b)==(1,2))
    shift = Q(2*4*m,side)  # pi < 4
    order = 2*(1+shift**2)
    reservoir = 1+2*m*Q(1,2)
    check("shift", order==20)
    check("faces", 2*b*reservoir==14)
    for K in range(1,2*m+1):
        inside = set(range(-2*K,2*K+1))
        for sign in (-1,1):
            out = {k+sign*m for k in inside}-inside
            check(f"slices_{K}_{sign}", len(out)==min(len(inside),m))

    # Exact one-axis mask stress test, u=0. Not an admitted opposite pair.
    K=2
    z={0:S.Integer(1),m//2:1+S.I}
    test={}
    grad=z.copy()
    for i,x in z.items():
        for k in (i-m,i+m):
            test[k]=test.get(k,0)+x/2
        for j,y in z.items():
            for k,w in z.items():
                p=i-j+k
                grad[p]=grad.get(p,0)+x*S.conjugate(y)*w
    def imag_sum(indices):
        return S.simplify(2*b*S.im(sum(S.conjugate(test[k])*grad.get(k,0)
                                        for k in indices)))
    retained=imag_sum(k for k in test if abs(k)<=2*K)
    check("full_rotation", imag_sum(test)==0)
    check("retained", retained == -2)
    check("discarded", imag_sum(k for k in test if abs(k)>2*K)==-retained)
    return dict(order_factor=str(order),reservoir_factor=str(2*b*reservoir),
                projected_example=str(retained),role="Mask test only")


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
                "strategy/physical-candidates/T-055-STATE-032-result-v1.json",
                "claims/C6-SPACETIME-SIGNATURE/notes/cell-readback-261230-v1.0.tex.txt"}
    required.update({"claims/C6-SPACETIME-SIGNATURE/notes/internal-exchange-261112-v1.0.tex.txt",
                     "strategy/physical-candidates/TECT-EXCH-001-contract-v1.json",
                     "verification/lean/Tect/CellReadback.lean"})
    required.update(read(previous.CONTRACT)["source_sha256"])
    check("direct_sources", required <= spec["source_sha256"].keys())
    check("replay", previous.verify()==old)
    ref=read(previous.CONTRACT)
    check("frozen", all(spec[k]==ref[k] for k in
                        ("scope","inputs","readout","domain","observable","order","later")))
    costs = margins(spec,old,check)
    test = fixtures(spec,check)
    return dict(id="R-631",contract_sha256=PIN,verifier_sha256=digest(Path(__file__)),
                checks=checks,inherited_R630=len(old["checks"]),bounds=costs,
                fixture=test,scope="Exact scalar, timing and projection checks, not a flow proof.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/ReadSkew.lean"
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
    print("READ-SKEW: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

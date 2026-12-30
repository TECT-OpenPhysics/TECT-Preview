"""R-629 level map and uniform transfer checks, not a flow solver."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

import sympy as S

import noisy_record as previous
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-30"
__version_issued__ = "2026-12-30"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-031-contract-v1.json"
PIN = "ab66f27efc897af05251eca10fdd43a1d4ff974ecc5e33beccd5b677c3156d25"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-30-level-bands.json"
read, digest = previous.read, previous.digest


def levels(cfg, check):
    # Exact real Jacobian, energy and charge both normalized by volume.
    x, y, r, p, m, e, b = S.symbols("x y r p m e b", real=True)
    a = 1+y
    sigma = x**2+a**2*b**2

    def avg(poly):
        poly = S.Poly(poly.expand(), b)
        moments = {0:1, 2:r**2, 4:m}
        return sum(coeff*moments[degree] for (degree,), coeff in poly.terms())

    charge = avg(sigma-b**2)
    energy = charge/2+avg(sigma**2-b**4)/4-e*p*x
    jac = S.Matrix([energy, charge]).jacobian([x, y]).subs({x:0, y:0})
    check("base", all(t.subs({x:0, y:0})==0 for t in [charge, energy]))
    check("energy_response", jac[0,0]==-e*p and jac[0,1]==r**2+m)
    check("charge_response", jac[1,0]==0 and jac[1,1]==2*r**2)
    check("determinant", S.expand(jac.det()+2*e*p*r**2)==0)
    check("blind_without_exchange", jac.det().subs(e,0)==0)
    side = cfg["readout"]["geometry"]["side"]
    volume = side**cfg["readout"]["geometry"]["dimension"]
    check("volume", volume==4096 and Q(11008,27)/volume==Q(43,432))
    check("total_units", (jac*volume).det()==volume**2*jac.det())
    cf = cfg["inputs"]
    n, radius = cf["N"], cf["M"]
    for j,phase in enumerate(cf["diagonal_phases_in_pi"]):
        waves = {}
        for k,w in [((0,n,0),1), ((0,0,n),1), ((0,n,n),(-1)**phase[0]),
                    ((0,n,-n),Q(cf["a"])*(-1)**phase[1])]:
            waves.update({l:w*v for l,v in previous.cosine(*k).items()})
        def low(d):
            return {k:v for k,v in d.items() if v and max(map(abs,k))<=radius}
        sq = previous.mul(waves,waves)
        cs = previous.cosine(1,0,0)
        axial = previous.mul(cs,cs)
        power = previous.mul(axial,axial)
        check("only_mass_"+str(j), low(sq)=={(0,0,0):(3+Q(cf["a"])**2)/2})
        check("current_"+str(j), all(not low({k:k[i]*v for k,v in waves.items()})
                                    for i in range(len(cf["mode"]))))
        check("conversion_"+str(j), not low(previous.mul(power,waves)))
        check("sixth_"+str(j), tuple(cf["mode"]) not in (low(power) | low(sq)))
    return dict(jacobian=str(jac), determinant=str(jac.det()), volume=volume)


def budgets(old, check):
    # Free choices for splitting the strict margins, never fitted to data.
    growth, initial, debit, root = Q(65,64), Q(2,3), Q(1,96), Q(5,6)
    check("distance", Q(old["distance2"]) < initial**2)
    eff = initial+2*debit
    check("effective", eff==Q(11,16) and eff < root**2)
    check("gradient_slack", Q(3,4)+3*Q(1,12)==1)
    check("mass_slack", 1+Q(1,4) < 2)
    density = 1-2*growth*root/8
    leak = 4*growth*(1+root)/32
    net = density-leak-Q(old["initial"])
    check("density", density > Q(old["density"]))
    check("defect", leak < Q(old["leakage"]))
    check("transport", net > Q(old["transport"]))
    check("inflating_tail_matters", growth*(1+Q(7,8))>Q(15,8))
    check("double_budget_fails", Q(3,4)+2*debit>Q(7,8)**2)
    d, l, t, u, v = S.symbols("d l t u v")
    # bivariate variation under a real linear reference test.
    shifted = d - t + l*v/2
    recast = d + l*(u+v/2) - (t+l*u)
    check("shift", S.expand(shifted-recast)==0)
    check("wrong_charge_sign", S.expand(shifted-recast+2*l*(u+v/2))!=0)
    for i, sign in enumerate((-1,1)):
        for j, other in enumerate((-1,1)):
            check(f"two_sided_{i}_{j}", abs(sign*debit+other*debit)<=2*debit)
    return {k:str(v) for k,v in dict(effective=eff, density=density, leakage=leak,
                                      transport=net).items()}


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
    check("replay", previous.verify()==old)
    ref=read(previous.CONTRACT)
    check("frozen", all(spec[k]==ref[k] for k in ("inputs","readout","observable","order")))
    check("new_domain", spec["domain"]!=ref["domain"])
    response = levels(spec, check)
    margins = budgets(old["relative_bounds"], check)
    return dict(id="R-629",contract_sha256=PIN,verifier_sha256=digest(Path(__file__)),
                checks=checks,inherited_R628=len(old["checks"]),response=response,
                relative_bounds=margins,scope="Algebra and Fourier supports, not flow estimates.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/LevelBands.lean"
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
    print("LEVEL-BANDS: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

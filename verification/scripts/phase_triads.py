"""Exact fixtures for the R-624 finite correlation certificate, not a PDE solver."""
import argparse
from fractions import Fraction as Q
from itertools import combinations_with_replacement
import json
from pathlib import Path

import sympy as S

import robust_sixth as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-29"
__version_issued__ = "2026-12-29"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-026-contract-v1.json"
PIN = "aad9210891b809df57f5fc604de3f1f4751232b179e7c165f4eaf75dc31a2e9e"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-29-phase-triads.json"
read, digest = prior.read, prior.digest


def support(spec):
    par, slots = spec["inputs"], spec["readout"]
    chars = {f"x{i}": (1, 0, 0) for i in slots["axial"]}
    for name, (y, z) in slots["transverse"].items():
        for sign, prefix in ((1, ""), (-1, "-")):
            chars[prefix+name] = (2, sign*y*par["N"], sign*z*par["N"])
    return chars


def low_degree(chars, check):
    # All nonzero slots restricted to the references. Repeated order
    # components have the same character. Keep both conjugate choices.
    alphabet = {(sg*w, sg*y, sg*z, int(w == 2))
                for w, y, z in chars.values() for sg in (-1, 1)}
    counts = []
    for degree in range(1, 6):
        odd = [xs for xs in combinations_with_replacement(sorted(alphabet), degree)
               if sum(x[3] for x in xs) % 2 and all(sum(col) == 0 for col in
                   zip(*(x[:3] for x in xs), strict=True))]
        check(f"odd_reservoir_neutral_degree_{degree}", bool(odd) == (degree == 5))
        counts.append(len(odd))
    return counts


def matrix_test(chars, slots, check):
    # Integer relations on a phase torus, not just real matrix rank.
    labels = list(chars)
    rows = dict(zip(labels, S.eye(len(labels)).tolist(), strict=True))

    def v(k):
        return S.Matrix([rows[k]])

    pins = [v("x0"), v("A"), v("B")]
    edges = [v(f"x{i}")-v("x0") for i in slots["axial"] if i]
    edges.extend(v(i)+v(j)-v(k)-2*v("x0") for i, j, k in slots["triads"])
    E, C = S.Matrix.vstack(*edges), S.Matrix(list(chars.values()))
    check("invariant", (E*C).is_zero_matrix)
    check("wrong_common_weight", not (E*C.applyfunc(lambda x: 1 if x == 2 else x)).is_zero_matrix)
    check("missing_conjugate", not ((edges[-1]+4*v("x0"))*C).is_zero_matrix)
    check("missing_edge", E[:-1, :].rank() < len(labels)-len(pins))
    F = S.Matrix.vstack(*pins, E)
    check("unimodular", abs(F.det()) == 1)
    check("doubled_relation_ambiguity", abs(S.Matrix.vstack(*pins, E[:-1, :],
          2*edges[-1]).det()) == 2)
    # l1 row sums of inverse on unpinned phase error entries bound path lengths.
    cost = [sum(abs(int(x)) for x in row) for row in F.inv()[:, len(pins):].tolist()]
    check("max_path", max(cost) == 5)
    check("readings", len(labels)+len(edges) == 19)
    return dict(zip(labels, cost, strict=True))

def readings(modes, slots):
    powers = [(z*S.conjugate(z)).expand() for z in modes.values()]
    anchor = S.conjugate(modes["x0"])
    cross = [S.re(modes[f"x{i}"]*anchor) for i in slots["axial"] if i]
    triads = [S.re(modes[i]*modes[j]*S.conjugate(modes[k])*anchor**2)
              for i, j, k in slots["triads"]]
    return [S.expand(x) for x in powers+cross+triads]


def signals(spec, chars, check):
    slots = spec["readout"]
    nt = len(slots["triads"])
    ratios = [S.Rational(x, 5) for x in (3, 4)]
    rotations = (ratios[0]+S.I*ratios[1], S.I, ratios[1]-S.I*ratios[0])
    templates = []
    alpha = S.Symbol("alpha", real=True)
    for sign in (-1, 1):
        ref = {k: S.Integer(sign if y*z else 1) for k, (_, y, z) in chars.items()}
        signal = readings(ref, slots)
        templates.append(signal)
        check(f"template_{sign}", signal == [1]*(len(signal)-nt)+[sign]*nt)
        moved = {k: S.expand_complex(ref[k]*S.prod(t**j for t, j in
                 zip(rotations, chi, strict=True))) for k, chi in chars.items()}
        check(f"shift_and_phase_{sign}", readings(moved, slots) == signal)
        pert = {k: z*(alpha if chars[k][0] == 2 else 1) for k, z in ref.items()}
        values = readings(pert, slots)
        check(f"moving_example_{sign}", values[-nt:] == [sign*alpha**3]*nt
              and values.count(alpha**2) == sum(w == 2 for w, _, _ in chars.values()))
        # A missed negative mode: all powers and all but one edge still match.
        fake = dict(ref)
        fake["-C"] *= -1
        check(f"hidden_flip_{sign}", sum(x != y for x, y in
              zip(readings(fake, slots), signal, strict=True)) == 1)
    check("template_distance", max(abs(x-y) for x, y in
          zip(*templates, strict=True)) == 2)


def estimates(spec, paths, check):
    a = Q(spec["inputs"]["a"])
    check("axial_mass", Q(2, 3)*(1+2*Q(1, 2)**2) == 1)
    check("transverse_mass", (6+2*a*a)/(2*(3+a*a)) == 1)
    t = S.Symbol("t")
    check("reciprocal", S.expand(1-(1-3*t)*(1+t)**3) == 6*t**2+8*t**3+3*t**4)
    check("phase_loss", S.expand((1-t)*(1-3*t)-(1-4*t)) == 3*t**2)
    check("chord", 2*4 <= 3**2)
    modulus_sq = (1+max(paths.values())*3)**2 + 1
    check("parseval_budget", modulus_sq == 257)
    check("noisy_accept", Q(1, 4)+Q(1, 2) < 1 and 2*Q(1, 4) == Q(1, 2))
    check("margin", 1-2*Q(1, 8) == Q(3, 4) and Q(3, 4)-4*Q(1, 16) == Q(1, 2))
    return modulus_sq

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
    check("replay_R623", prior.verify() == old)
    ref = read(prior.CONTRACT)
    check("pair", all(spec[k] == ref[k] for k in ("inputs", "scope", "observable")))
    chars = support(spec)
    check("distinct_slots", len(set(chars.values())) == 9 and len(chars) == 11)
    counts = low_degree(chars, check)
    paths = matrix_test(chars, spec["readout"], check)
    signals(spec, chars, check)
    modulus = estimates(spec, paths, check)
    return dict(id="R-624", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R623=len(old["checks"]), phase_paths=paths,
                odd_neutral_character_counts=counts, parseval_factor=modulus,
                scope="Exact finite algebra; analytical estimates and PDE transfer in note.")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/PhaseTriads.lean"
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
    print("PHASE-TRIADS: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

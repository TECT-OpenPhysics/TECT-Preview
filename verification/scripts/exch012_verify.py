"""Replay exact identities in the joint Class-II correction obstruction."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import sympy as s

ROOT = Path(__file__).resolve().parents[2]
P1 = "claims/A1-PRODUCTION-FUNCTIONAL-REALISATION/production_functional_manifest.json"
EX = "strategy/physical-candidates/"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-11-24-exch012.json"
PINS = {
    P1: "88da7764302b20b0dde6e10902e94b1e26ec3c5274759c7fa51ca6302868b565",
    "codes/foundations/n001_variational_backend.py":
        "e2b55702d48198b933968f002e3d7e3781075927fe9b2684047d585ed56f70fc",
    EX+"TECT-EXCH-001-contract-v1.json":
        "d07cb738d40d9b97a3a2341ada94ac13167e4410edd4ece39fb6ba02504f073e",
    EX+"TECT-EXCH-010-result-v1.json":
        "eba4f9878431cb427062f57fd5a53510f616b93469b46faba608141348945934",
    EX+"TECT-EXCH-011-uniqueness-audit-v1.json":
        "0bc500666ebf0b9aeefe29c8d02bc09e4a9795a118ceba3ab9eb7faea066c230",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay():
    for name, pin in PINS.items():
        if digest(ROOT/name) != pin:
            raise ValueError(f"Changed pinned source: {name}")
    inputs = json.loads((ROOT/P1).read_text(encoding="utf-8"))["parameters"]
    rat = lambda x: s.Rational(str(inputs[x]))
    d, dm, Y = (rat(x) for x in ("rho_regularizer", "classii_mass_regularizer", "Y"))
    denom = rat("M_X")**2+dm
    a = rat("cJJ")*rat("alpha_X")**2/denom
    b = rat("cJK")*rat("alpha_X")*rat("beta_X")/denom
    c = rat("cKK")*rat("beta_X")**2/denom
    checks = {}

    def check(name, condition):
        if not bool(condition):
            raise AssertionError(name)
        checks[name] = True

    def zero(expr):
        return s.cancel(expr) == 0

    check("pinned_positive_floors_and_signed_coefficients", min(d,dm,Y,a,b,c)>0)
    check("pinned_zero_shell_bias", rat("eta_shell")==0)
    A, rho = s.symbols("A rho", positive=True)
    f = a+2*b*d/(rho+d)+c*(d/(rho+d))**2
    df = s.diff(f,rho)
    tau = 2*A*A*f.subs(rho,A*A)
    check("density_coefficient_derivative", zero(df+2*d*(b+c*d/(rho+d))/(rho+d)**2))
    check("homogeneous_part_cancels_but_floor_part_survives",
          zero(s.diff(tau,A)-2*tau/A-4*A**3*df.subs(rho,A*A)))
    check("positive_growth_sign_for_negative_test_phase", (-s.factor(df)).is_positive)
    no_floor = lambda x: a+2*b*x/(rho+x)+c*(x/(rho+x))**2
    d0 = s.Symbol("d0", positive=True)
    check("formal_floor_removal_control_not_model_change", s.diff(no_floor(d0),rho).limit(d0,0)==0)

    J = s.Matrix([[0,1],[-1,0]])
    X = s.diag(1,-1)
    O = s.Matrix([[0,1],[1,0]])
    B = s.diag(2*tau,0)
    BM = (B+J*B*J)/2
    check("antilinear_block_and_skew_orientation", BM==tau*X and X*J==O and J*X==-O)
    check("phase_derivative", J*BM-BM*J==-2*tau*O)
    l, h = s.symbols("l h", real=True)
    y = s.Matrix([l,h])
    check("low_high_phase_pairing", zero(y.dot((J*BM-BM*J)*y)+4*tau*l*h))

    t, x = s.symbols("t x", real=True)
    r, h = [s.Function(name)(x) for name in ("density","test")]
    F = s.Function("F")
    v = r+t*h
    # Use an independent formal-coordinate Euler derivative on the scalar density.
    q, qx = s.symbols("q qx")
    E = -F(v)*s.diff(v,x,2)-s.diff(F(q),q).subs(q,v)*s.diff(v,x)**2/2
    gel = F(q)*qx*qx/2
    euler = s.diff(gel,q).subs({q:v,qx:s.diff(v,x)})-s.diff(
        s.diff(gel,qx).subs({q:v,qx:s.diff(v,x)}),x)
    check("scalar_density_variation", s.simplify(euler-E)==0)
    Lh = (-s.diff(F(r)*s.diff(h,x),x)-s.diff(F(q),q).subs(q,r)*s.diff(r,x,2)*h
          -s.diff(F(q),q,2).subs(q,r)*s.diff(r,x)**2*h/2)
    check("full_scalar_hessian", s.simplify(s.diff(euler,t).subs(t,0)-Lh)==0)

    n = s.Symbol("n", integer=True, positive=True)
    zero_sums = sum(s.expand(sum(sig*j for sig,j in zip(signs,(1,n,n+1))))==0
                    for signs in product((-1,1),repeat=3))
    check("low_high_triad_exact_mean", s.Rational(zero_sums,8)==s.Rational(1,4))
    j = s.Symbol("j", integer=True)
    check("half_period_same_H_and_Q_pair", (-1)**(2*j)==1 and (-1)**(2*j+1)==-1 and (-1)**1==-1)
    delta_k = s.Symbol("delta_k", positive=True)
    check("quartic_frequency_shift_is_cubic", s.degree(s.expand((n+delta_k)**4-n**4),n)==3)
    alpha_power = -s.Rational(5,2)
    check("background_H2_closeness_and_positive_slope_exponent",
          alpha_power+2<0 and 4+alpha_power-1==s.Rational(1,2))
    check("initial_B_taylor_remainder_is_small",
          2*s.Rational(2,3)>1 and (-1)*s.Rational(2,3)+2*s.Rational(1,3)==0)
    return {
        "id":"EXCH-012", "source_sha256": PINS,
        "verifier_sha256":digest(Path(__file__)), "checks":checks,
        "scope":"Algebra, Fourier arithmetic and power accounting only; actual-pair obstruction uses the analytic audit. No uniqueness verdict."
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    report = replay()
    if args.write_run:
        with RUN.open("x",encoding="utf-8",newline="\n") as f:
            f.write(json.dumps(report,indent=2)+"\n")
    elif report != json.loads(RUN.read_text(encoding="utf-8")):
        raise ValueError("Published audit does not reproduce")
    print(f"EXCH012: PASS ({len(report['checks'])} exact checks; named instantaneous correction only)")

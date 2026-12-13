"""Replay EXCH-018 comparable-radii jet exclusions. Not a PDE solver."""

import argparse
from functools import lru_cache
import json
from pathlib import Path

import sympy as S

from exch017_profiles import PINS as PARENT, RUN as OLD_RUN, digest, replay as prior


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch018.json"
PINS = {
    **PARENT,
    "strategy/physical-candidates/TECT-EXCH-017-result-v1.json":
        "374c3c6ef411e253f37ea0ba1fd802b6cf5ebd184d1852b9ef7209c57af55f8a",
    "verification/scripts/exch017_profiles.py":
        "9a1d768d3c0529417c400ea7d7896309efc368466505fab64f0dd14bac39b6c1",
    "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-13-exch017.json":
        "398614e8bbda41e5bacfcaf0f7a159af26794aa2e8befb924ee33cdf15aad079",
}
z, t, w = S.symbols("z t w")
f = S.factor


@lru_cache(None)
def num(x):
    return S.fraction(f(x))[0]


def replay():
    for path, expected in PINS.items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Changed source: {path}")
    checks, records = {}, {}

    def check(name, ok):
        if not bool(ok):
            raise AssertionError(name)
        checks[name] = True

    old = json.loads(OLD_RUN.read_text(encoding="utf-8"))
    old.pop("partial_lean")
    check("R587_replay", old == prior())
    # Differentiate the limiting kernel directly before testing jet identities.
    x, y = S.symbols("x y")
    root = S.sqrt(x*x+y*y-1)
    jet = S.Matrix(3, 3, lambda i, j:
                   S.diff(root, x, i+1, y, j+1).subs({x:1, y:1}))
    check("mixed_derivatives", jet == S.Matrix([[-1,2,-6],[2,-10,54],[-6,54,-450]]))
    check("mixed_nonsingular", jet[:2,:2].det() != 0)
    eta = 2-S.Rational(5,12)
    area = S.Rational(1,3)
    forced = (eta-3*area)/2
    check("noise_margin", eta > 3*S.Rational(1,2) > 4*area)
    check("integer_minor_errors", 2-eta-2*area < 0 and 3-eta-3*S.Rational(1,2) < 0)
    check("tetrahedron", 6*forced > S.Rational(3,2) and
          S.Rational(3,2)-eta-3*forced+2*area < 0)
    for eps in (1,-1):
        label = "sum" if eps == 1 else "difference"
        upper = S.Rational(1,2) if eps == 1 else S.Integer(1)
        rows = records[label] = {}

        def test(key, ok):
            check(label+"_"+key, ok)

        def exclude(key, poly, forbidden=()):
            # Endpoints are outside the admissible open interval.
            poly = S.Poly(poly, z, domain=S.QQ)
            if poly.is_zero:
                raise AssertionError("identically zero "+key)
            for divisor in (z, z-upper, *forbidden):
                divisor = S.Poly(divisor, z, domain=S.QQ)
                while (common := poly.gcd(divisor)).degree() > 0:
                    poly = poly.exquo(common)
            count = int(poly.count_roots(0,upper))
            rows[key] = dict(degree=int(poly.degree()), roots=count)
            test(key, count == 0)

        # r, q are limiting squared radii; a, b in this calculation
        # denote the longitudinal fractions p, 1-p of the proof.
        r,q=2*z/(1+eps*z*z),(1-eps*z*z)/(1+eps*z*z)
        a=f((1+r-q)/2); b=f(1-a); k=f(r-a*a)
        L=f(eps/r); M=f(1/q); R=f(L-eps*L**3); W=f(M-M**3)
        A=f((L-a)/(2*k)); B=f((b-M)/(2*k)); H=f(-S.Rational(3,4)-k*A*B)
        u0=f(S.Rational(1,4)+k*A*A); v0=f(S.Rational(1,4)+k*B*B)
        u=u0+t; v=v0+H*H/t
        P=f((R/2-b*u)/k)
        def Q(y): return (a*y-W/2)/k
        def K(y): return 1+y/2-k*Q(y)*A
        def Z(y): return -5-u*y-k*P*Q(y)
        J=f(1+u/2-k*P*B)
        p=f(-6*L*(1-eps*L*L)**2/(2-3*L+eps*L**3)); s=p/2-3
        D=f((s*u-p/2)/3+u/2-k*P*A)
        Hn=num(H)
        def res(A1,A2): return S.resultant(num(A1),num(A2),t)
        test("parametrization", f(eps*r**2+q**2-1)==0)
        test("third_equation", f((1-L-R/2)*p-3*eps*L**2*R+3*R)==0)
        test("fourth_mixed_excludes", f((p-5*s)-27)==f(-3*(p+8)/2))
        for key, value in (("triangle",k),("jet_inverse",2-3*L+eps*L**3),
                           ("other_inverse",2-3*M+M**3),("pi_not_minus_eight",p+8),
                           ("other_pi_not_minus_eight",-6*M*(M+1)**2/(M+2)+8)):
            exclude(key, num(value))
        det = H*Z(v0+w)-J*K(v0+w)
        exclude("speed_x",num(det.diff(t).subs(w,0)))
        exclude("speed_y",num(det.diff(w).subs(t,0)))
        # Independent derivatives of the two inverse radius functions.
        def derivatives(r0, sign):
            g = S.sqrt(r0**2+sign*(x*x-1))
            return [f(S.diff(g,x,i).subs(x,1).subs(S.sqrt(r0**2),r0))
                    for i in (1,2,3)]

        # Differentiate with a positive symbol to avoid square-root branch ambiguity.
        rpos = S.Symbol("rpos",positive=True)
        dr = [f(vv.subs(rpos,r)) for vv in derivatives(rpos,eps)]
        dq = [f(vv.subs(rpos,q)) for vv in derivatives(rpos,1)]
        test("shell_derivatives", all(f(xx-yy)==0 for xx,yy in zip(
             dr+dq,[L,R,-3*eps*L**2*R,M,W,-3*M**2*W])))
        dot = S.Matrix([1-r-q,1-L,-R,-dr[-1]]).row_join(
            S.Matrix([[1-M,-W,-dq[-1]]]).col_join(jet))
        exclude("full_jet_det",num(dot.det(method="berkowitz")))
        # H=0 cannot be divided out before treating both singular cases.
        for key, expr in (("J0",J.subs(t,0)),("K0",K(v0)),("D0",D.subs(t,0)),
                          ("exception",res(J,t*Z(v0)-D*K(v0)))):
            test("coprime_"+key,S.degree(S.gcd(Hn,num(expr)),z)==0)
        G = res(H*D-t*J,t*(H*Z(v)-J*K(v)))
        exclude("regular_resultant", G, (Hn,))
    return dict(id="EXCH-018", source_sha256=PINS, verifier_sha256=digest(Path(__file__)),
                checks=checks, open_intervals=records,
                scope="Compact radius algebra only. Full joint endpoint unresolved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-run", action="store_true")
    args = parser.parse_args()
    result = replay()
    if args.write_run:
        with RUN.open("x",encoding="utf-8",newline="\n") as out:
            out.write(json.dumps(result,indent=2)+"\n")
    elif result != json.loads(RUN.read_text(encoding="utf-8")):
        raise ValueError("Run mismatch")
    print(f"EXCH018: PASS ({len(result['checks'])} exact checks; compact algebra only)")

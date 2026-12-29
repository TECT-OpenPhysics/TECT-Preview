"""Interval enclosure of the fifth charge jet, not a flow simulation."""
import argparse
from collections import defaultdict
from fractions import Fraction as Q
import json
import re
from pathlib import Path

from flint import arb, ctx
import fixed_limit as prior
import pah_v2_gd001_lean as harness

__version__ = "1.0.0"
__first_issued__ = "2026-12-29"
__version_issued__ = "2026-12-29"
ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-STATE-024-contract-v1.json"
PIN = "0583a1f4a443e9472753762b91ca8c21f2c4257eefcb838c6b1f3ad959d29ce4"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-29-sixth-transport.json"
read, digest = prior.read, prior.digest


def scale(poly, power, order):
    # (power + f d/df)^order on a polynomial in j = d/(d+f^2).
    for _ in range(order):
        out = [0]*(len(poly)+1)
        for i, c in enumerate(poly):
            out[i] += (power-2*i)*c
            out[i+1] += 2*i*c
        poly = out
    return poly


def evaluate(poly, j):
    y = poly[-1]
    for v in reversed(poly[:-1]):
        y = y*j+v
    return y


def integrate(par, N, g, ratio, p, cells):
    # Uniform range quadrature, using evenness and pi periodicity.
    k = arb.pi()*2/par("Lx")
    Z, lam, gam = (par(n) for n in ("Z", "lambda", "gamma"))
    d = par("rho_regularizer")
    den = par("M_X")**2+par("classii_mass_regularizer")
    ax, bx = par("alpha_X"), par("beta_X")
    a = par("cJJ")*ax**2/den
    b = par("cJK")*ax*bx/den
    c = par("cKK")*bx**2/den
    K = [a, 2*b, c]
    P = [a+b, b+c]
    W = [q/2 for q in scale(K, 2, 1)]
    V = [P[0]+2*b, P[1]-4*b, 2*b]
    polys = (K, W, P, V, scale(K, 2, 1), scale(W, 1, 1),
             scale(P, 2, 1), scale(V, 1, 1), scale(K, 3, 1), scale(W, 3, 1),
             scale(K, 4, 3), scale(W, 4, 3), scale(K, 4, 2),
             scale(K, 3, 2), scale(W, 3, 2))
    F = (p*8/3).sqrt()

    def L(n):
        return (k*n)**4+Z*(k*n)**2

    weights = [(n, F/(2 if n == 6 else 4),
                0 if n == 6 else 2) for n in (4, 6, 8)]
    u = (k*N)**2
    sums = [arb(0) for _ in range(9)]
    for i in range(cells):
        t = arb(2*i+1, 1)*arb.pi()/(4*cells)
        f = F*t.cos()**2
        df = -F*k*(2*t).sin()
        ddf = -2*F*k**2*(2*t).cos()
        lf = F*L(2)*(2*t).cos()/2
        z = dz = ddz = lz = zd = arb(0)
        for n, amp, m in weights:
            coef = amp*(L(n)-L(m))
            term = coef*(n*t).cos()
            z += term
            zd += amp*k**2*(m**2-n**2)*(n*t).cos()
            dz -= coef*n*k*(n*t).sin()
            ddz -= term*(n*k)**2
            lz += term*L(n)
        h = f*f
        j = d/(d+h)
        A, B, D, E, A1, B1, D1, E1, U, V1, S, R, X, U2, V2 = (
            evaluate(poly, j) for poly in polys)

        def form(s, r):
            return -4*f*(s*f*ddf+r*df**2)

        def deriv(s, r, s1, r1):
            return -4*(z*(f*s1*ddf+r1*df**2)+h*s*ddz+2*f*r*df*dz)

        C, O = form(A, B), form(D, E)
        Cz, Oz = deriv(A, B, A1, B1), deriv(D, E, D1, E1)
        Cf = form(U, V1)
        expo = form(S, R) + 8*u*f*h*X
        nl, dn = (lam+gam*h)*h*f, (3*lam+5*gam*h)*h
        # Linear terms supported on disjoint harmonics integrate to zero.
        base = 4*(lz*nl + z*dn*(lf+nl)) - ratio*z*(nl+dn*f)
        base += g**2*z*(64*lam+216*gam*h-10)*h*f
        first = 4*(Cz*(lf+nl)+(lz+dn*z)*C)-ratio*z*(C+Cf)+g**2*z*expo
        # Mixed axial/transverse dispersion commutator.
        cross = 8*g**2*zd*(-4*u/3)*(10*lam+27*gam*h-arb(3)/2)*h*f
        cross_ii = 8*g**2*zd*((-4*u/3)*(form(U2, V2)+(Cf-C)/2)
                               - (4*u**2/3)*h*f*(10*A+8*A1))
        block = (base, first, 4*C*Cz, 4*O*Oz,
                 4*(z*nl+f*dn*z), 4*(z*C+f*Cz), 4*(z*O+f*Oz), cross, cross_ii)
        for ix, val in enumerate(block):
            sums[ix] += val
    return [s/cells for s in sums]


def algebra(check):
    # Independent coefficient collection before combining scaling derivatives.
    import sympy as s
    g, m, n, h, A, HA, IA, HF, H12, H21, H3, H11, HB, HC = s.symbols(
        "g m n h A HA IA HF H12 H21 H3 H11 HB HC")
    # H12 = E R''[Bu,B^2u], H11 = E B R''[Bu,Bu].
    # HB = E B H(B^2u), HC = E B^2 H(Bu). H21 is the axial R''[u,u].
    e = g/2
    x20 = -(IA+g*e*h)/2
    Z = g*(HC-m*A)/2     # modulo constant multiples of u
    Y = (-g**2*(HB+H11)/2+g*(3*e*m*h/2+Z))/3
    r = 2*m+n
    Hx3 = g*(-m*HA+(r-g**2*m)*HF)/6
    a3 = -2*g**2*m*h/3
    V = (-Hx3+g**3*H12/2+g*m*(HA-IA)/2+g**3*H3/6
         +g*(m*x20-3*g*e*m*h/2+a3+Y+e*g*m*h/2+r*A/2))/4
    W = V-g*Y-g*m*x20/2+g**2*Z/2-g*(r-g**2*m)*A/6
    exp3 = m*(A+HF)+3*(HB+HC+H12+H11)+H3
    target = 4*m*HA-r*(A+HF)+g**2*(exp3-10*m*h)
    check("axial_collect", s.expand(24*W/g-target) == 0)
    check("linear_in_g_channel", s.expand(target.subs(g, 0)) != 0)
    check("omit_hessian_fails", s.expand(24*W/g-target.subs(HA, 0)) != 0)
    b1, b2, b3, q, dq = s.symbols("b1 b2 b3 q dq")
    # q=f k, dq=f^2 k'; b1=<B^2 lap B>/m, b2=<B (lap B)^2>/m,
    # b3=<lap(B^2) lap B>/m; all transverse derivatives physical.
    grad = b3/2-b2
    y3 = g**2/6*(-b1*(A+H21-3*h/2)+q*(b2+2*grad)+dq*(2*b2+grad))
    y2 = g/2*(b1*(HF-A)-q*b3)
    u = s.Symbol("u")
    actual = ((-2*g*y3+g**2*y2)*3/g**3).subs({b2: 5*u**2/3, b3: 2*u**2})
    expected = b1*(H21+3*HF/2-A/2-3*h/2)-u**2*(10*q+8*dq)/3
    check("cross_collect", s.cancel(actual-expected) == 0)
    check("mixed_discard_detected", s.expand(expected).coeff(H21) == b1)


def moments(x, check):
    a = Q(x["a"])
    wave = {(s*i, s*j): v for i, j, v in
            [(1, 0, 1), (0, 1, 1), (1, 1, 1), (1, -1, a)] for s in (1, -1)}

    def mul(a, b):
        out = defaultdict(int)
        for (i, j), v in a.items():
            for (k, l), w in b.items():
                out[i+k, j+l] += v*w
        return out

    def lap(v):
        return {k: -(k[0]**2+k[1]**2)*y for k, y in v.items()}

    def mean(v):
        return v.get((0, 0), 0)

    sq = mul(wave, wave)
    cube = mul(wave, sq)
    m = mean(cube)
    check("triangle", m == 12*(1+a) and mean(sq) == 2*(3+a*a))
    check("no_low_leak", min(max(map(abs, i))*x["N"] for i in wave) > x["M"])
    check("lap1", mean(mul(sq, lap(wave)))/m == Q(-4, 3))
    check("lap2", mean(mul(wave, mul(lap(wave), lap(wave))))/m == Q(5, 3))
    check("lap3", mean(mul(lap(sq), lap(wave)))/m == 2)
    fifth = mean(mul(sq, cube))
    check("fifth", fifth == 2*(180+120*a*a+240*a+60*a**3))
    partner = {k: (-v if all(k) else v) for k, v in wave.items()}
    cube_minus = mul(partner, mul(partner, partner))
    check("reverse_triangle", mean(cube_minus) == -m and m > 0)
    check("translation", all(partner[i, j] == -v*(-1)**abs(i+j)
                             for (i, j), v in wave.items()))
    return m, fifth, mean(sq)


def verify():
    if digest(ROOT / CONTRACT) != PIN:
        raise ValueError("Contract drift")
    spec = read(CONTRACT)
    for path, pin in spec["source_sha256"].items():
        if digest(ROOT / path) != pin:
            raise ValueError(path)

    def source(suffix):
        path, = [p for p in spec["source_sha256"] if p.endswith(suffix)]
        return read(path)

    checks = {}

    def check(key, truth):
        if not truth or key in checks:
            raise ValueError(key)
        checks[key] = True

    old = source("-fixed-limit.json")
    old.pop("partial_lean")
    check("replay_R618", prior.verify() == old)
    x = spec["inputs"]
    check("pair", (x["mode"], x["M"], x["N"], x["a"]) == ([6, 0, 0], 6, 7, "1/100")
          and x["diagonal_phases_in_pi"] == [[0, 0], [1, 1]])
    check("absent", x["mode"][0] > 2*2)
    model = source("EXCH-001-contract-v1.json")["model"]["inserted_parameters"]
    e = Q(model["epsilon"])
    check("balance", Q(x["charge_weights"][0])*2*e == Q(x["charge_weights"][1])*e
          and e == Q(1, 16) and Q(model["omega"]) == Q(model["u"]) == 1)
    par = source("production_functional_manifest.json")["parameters"]
    check("domain", par["Lx"] == par["Ly"] == par["Lz"] == 16 and par["Y"] == 1
          and par["eta_shell"] == 0 and par["rho_regularizer"] > 0)
    check("mass", par["family_masses"] == [0, .03, .07] and par["k_lock"] == .15
          and par["z0"] == [1, 1, 1] and 0 < par["r"] < .5)
    algebra(check)
    m0, n0, norm = moments(x, check)
    # R-593 section 2 as quoted in the pinned R-614 preparation.
    ctx.prec = 100
    name, = [v for v in spec["source_sha256"] if "four-wave-" in v]
    data = (ROOT / name).read_text(encoding="utf-8")
    lo, hi = map(arb, re.search(r"(\.\d+)<r<(\.\d+)", data).groups())
    charge = arb(re.search(r"Q=V.*?=(\d+/\d+),", data).group(1))
    r = lo.union(hi)
    check("bracket", lo < hi and r.contains(lo) and r.contains(hi))
    p = 2*charge/par["Lx"]**3-2*r**2
    g = arb(str(2*e))
    amp = r/arb(str(norm)).sqrt()
    m = arb(str(m0))*amp**3
    ratio = 2+arb(str(n0))*amp**5/m
    check("levels", p > 0 and m > 0 and ratio > 2)
    cells = 4096
    blocks = integrate(lambda n: arb(str(par[n])), x["N"], g, ratio, p, cells)
    unit = arb("0.5", "0.5")
    mu = arb("0.375", "0.375")
    nu = arb(0, "0.75")
    b, a, c, d, l, k, j, cross, cross_ii = blocks
    omitted = b+unit*a+unit*c+unit*d+mu*(l+unit*k)+nu*j
    mixed = cross+unit*cross_ii
    check("mixed_signal", mixed > 0)
    enclosure = omitted+mixed
    jet = g*m*enclosure/60
    check("direction_uniform", enclosure > 12 and enclosure < 30)
    check("strict_gap", jet > arb("0.00003") and jet < arb("0.0001"))
    check("reversed_cross_not_equal", not mixed.overlaps(-mixed))
    return dict(id="R-622", contract_sha256=PIN, verifier_sha256=digest(Path(__file__)),
                checks=checks, inherited_R618=len(old["checks"]), cells=cells,
                bits=ctx.prec, scaled_open=["12", "30"], fifth_open=["3/100000", "1/10000"],
                scope="Outward intervals, formal coefficients, transverse sums. Analytic transfer in note.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean-cache", type=Path)
    p.add_argument("--write-run", action="store_true")
    args = p.parse_args()
    if not __debug__ or (args.write_run and not args.lean_cache):
        p.error("Assertions required; issuance requires Lean")
    result = verify()
    if args.lean_cache:
        harness.SOURCE = ROOT / "verification/lean/Tect/SixthTransport.lean"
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
    print("SIXTH-TRANSPORT: PASS", len(result["checks"]), "checks; partial Lean:",
          "executed" if args.lean_cache else "not rerun")


if __name__ == "__main__":
    main()

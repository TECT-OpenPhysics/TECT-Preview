"""Independent high-precision scalar Hessian, full propagator and rational half-space audit."""
import mpmath as mp


def audit(params, theory):
    with mp.workdps(92):
        def val(key):
            return mp.mpf(str(params[key]))

        f = mp.matrix([mp.mpf(str(x)) for x in params["family_masses"]])
        M = mp.diag(f)+val("k_lock")*(mp.eye(3)-mp.ones(3)/3)
        masses, basis = mp.eigsy(M)
        u = basis[:,0]
        e = mp.mpf(theory["model"]["inserted_parameters"]["epsilon"])
        lam,gamma = val("lambda"),val("gamma")
        s = -3*lam/(4*gamma)
        k = 2*(2*mp.pi/val("Lx"))**2

        def eff(y):
            p = s-2*y*y
            return ((val("r")+masses[0])*p/2+lam*p*p/4+
                    gamma*p**3/6+y*y/2+y**4/4-e*p*y)
        r = mp.findroot(lambda y: mp.diff(eff,y), (0,mp.mpf(".25")))
        p = s-2*r*r
        mu = (1+r*r-e*p/r)/2
        base = mp.matrix([*list(u*mp.sqrt(p)),r,0,0,0,0])
        pauli = [mp.matrix(z) for z in ([[0,1,0],[1,0,0],[0,0,0]],
                    [[0,-1j,0],[1j,0,0],[0,0,0]], [[1,0,0],[0,-1,0],[0,0,0]])]
        inner = lambda a,b: mp.re(mp.fdot(a,b,conjugate=True))

        def split(q):
            return mp.matrix([q[j]+1j*q[j+4] for j in range(3)]),q[3]+1j*q[7]

        def potential(q):
            v,b = split(q)
            d,t = inner(v,v),abs(b)**2
            return ((val("r")-mu)*d/2+inner(v,M*v)/2+lam*d*d/4+
                    gamma*d**3/6+(mp.mpf(".5")-mu)*t+t*t/4-
                    e*mp.re(b.conjugate()*mp.fdot(v,v)))

        def slopes(q,v):
            z,_ = split(q)
            w,_ = split(v)
            reg = inner(z,z)+val("rho_regularizer")
            denom = val("M_X")**2+val("classii_mass_regularizer")
            out = 0
            for T in pauli:
                a = 2*inner(w,T*z)
                b = a-inner(z,T*z)*2*inner(w,z)/reg
                j,c = val("alpha_X")*a,val("beta_X")*b
                out += (val("cJJ")*j*j+2*val("cJK")*j*c+val("cKK")*c*c)/(2*denom)
            return out

        unit = mp.eye(8)
        J = mp.zeros(8)
        for j in range(4):
            J[j,j+4],J[j+4,j] = 1,-1
        L = mp.matrix([2*base[i] if i<3 else 0 for i in range(8)])

        def shell(wave):
            def quadratic(v):
                w,_ = split(v)
                return (mp.diff(lambda t:potential(base+t*v),0,2)+2*wave*slopes(base,v)
                        +wave*(val("Z")+wave*val("Y"))*inner(w,w))
            H = mp.zeros(8)
            for j in range(8):
                for i in range(j+1):
                    a,b = unit[:,i],unit[:,j]
                    H[i,j] = H[j,i] = (quadratic(a+b)-quadratic(a-b))/4
            A = J*H
            if wave==4*k:
                return A
            roots,V = mp.eig(A)
            idx = max(range(8),key=lambda j:mp.re(roots[j]))
            g = mp.re(roots[idx])
            mode = V[:,idx]/mp.fdot(L,V[:,idx])
            W = mp.matrix([mp.re(x) for x in mode])
            assert mp.norm(A*W-g*W)<mp.mpf("1e-60")
            return A,g,W

        data = {2:shell(k),4:shell(2*k)}
        time = mp.log(2)/data[2][1]
        h = mp.exp(data[4][1]*time)
        result = dict(h=h, slow=data[4][1])
        A4,_,W4 = data[4]
        reverse = mp.matrix([x if j<4 else -x for j,x in enumerate(W4)])
        result["pairing"] = mp.fdot(reverse,-J*A4*W4)

        A8 = shell(4*k)
        H8 = -J*A8
        V = mp.matrix([0,0,0,0,*list(u/(2*mp.sqrt(p))),0])
        result["energy"] = mp.fdot(V,H8*V)/8
        result["bound2"] = 8*result["energy"]*mp.fdot(L,mp.lu_solve(H8,L))
        response = mp.fdot(L,mp.expm(time*A8)*V)
        result["response"] = response
        a = 1/mp.sqrt(2)
        beta = mp.mpf(39)/1000
        eta = mp.mpf(1)/200
        alpha = mp.sqrt(1-2*beta**2)
        c = mp.sqrt(mp.mpf(3)/8)
        correction = mp.findroot(lambda t: result["pairing"]*t*(a-t)
                                 +eta**2*result["energy"],0)
        result["correction"] = correction
        # Direct angular second derivative of the spatial density signal,
        # without the corner derivative or Chebyshev formulas.
        for name,h2,h4,amp in [("initial",1,1,0),("final",2,h,response)]:
            def field(v):
                x,y,z = 1,mp.cos(v),-1
                fast = 2*c*x*(y+z)+y*z
                slow = mp.sqrt(2)*(alpha+beta*(mp.cos(2*v)+1))
                return (a*h2*fast+((a-correction)*h4+correction/h4)*slow+
                        eta*amp*mp.cos(2*v))/(2*a*h2)
            result[name] = -mp.diff(field,mp.pi,2)
        return {key:mp.nstr(mp.re(x),24) for key,x in result.items()}

def cells():
    """Independent exact triple-plane intersection; no piecewise linear map."""
    from fractions import Fraction as F
    from itertools import combinations, product

    def dot(x,y):
        return sum(a*b for a,b in zip(x,y))

    def cross(x,y):
        return tuple(x[i]*y[j]-x[j]*y[i] for i,j in [(1,2),(2,0),(0,1)])

    def cell(dirs):
        # Each input vector v gives v.x <= |v|^2 / 2.
        half = [F(dot(v,v))/2 for v in dirs]
        vertices = set()
        for i,j,k in combinations(range(len(dirs)),3):
            x,y,z = dirs[i],dirs[j],dirs[k]
            v,w,u = cross(y,z),cross(z,x),cross(x,y)
            det = dot(v,x)
            if not det:
                continue
            p = tuple((v[m]*half[i]+w[m]*half[j]+u[m]*half[k])/det for m in range(3))
            if all(dot(n,p)<=r for n,r in zip(dirs,half)):
                vertices.add(p)
        faces = [{p for p in vertices if dot(n,p)==r} for n,r in zip(dirs,half)]
        faces = [f for f in faces if len(f)>=3]
        edges = {frozenset(f&g) for f,g in combinations(faces,2) if len(f&g)==2}
        assert len(vertices)-len(edges)+len(faces)==2
        return [len(vertices),len(edges),sorted(map(len,faces))]

    axes = [v for v in product((-1,0,1),repeat=3) if dot(v,v)==1]
    answer = {}
    for name,offset in [("balanced",(0,0,0)),("shifted",(1,3,9))]:
        star = [tuple(F(x,2)+F(t,1000) for x,t in zip(s,offset))
                for s in product((-1,1),repeat=3)]
        answer[name] = cell(axes+star)
        answer[name+"_distances"] = len(set(dot(x,x) for x in star))
    answer["four"] = cell([tuple(F(x,2) for x in v) for v in
                           [(1,0,0),(-1,0,0)]+[(0,y,z) for y,z in product((-1,1),repeat=2)]])
    return answer

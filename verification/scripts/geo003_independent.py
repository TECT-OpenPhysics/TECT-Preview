"""Independent high-precision energy polarization and forced-flow regression."""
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

        def second(v):
            w,_ = split(v)
            return (mp.diff(lambda t:potential(base+t*v),0,2)+2*k*slopes(base,v)
                    +k*(val("Z")+k*val("Y"))*inner(w,w))

        unit = mp.eye(8)
        H,J = mp.zeros(8),mp.zeros(8)
        for j in range(8):
            for i in range(j+1):
                a,b = unit[:,i],unit[:,j]
                H[i,j] = H[j,i] = (second(a+b)-second(a-b))/4
        for j in range(4):
            J[j,j+4],J[j+4,j] = 1,-1
        A = J*H
        roots,V = mp.eig(A)
        idx = max(range(8),key=lambda j:mp.re(roots[j]))
        g = mp.re(roots[idx])
        L = mp.matrix([2*base[i] if i<3 else 0 for i in range(8)])
        mode = V[:,idx]/mp.fdot(L,V[:,idx])
        W = mp.matrix([mp.re(x) for x in mode])
        assert mp.norm(A*W-g*W)<mp.mpf("1e-60")
        # Cubic functional on one equilateral Fourier triad. Differentiate
        # this scalar by exact polarization, without coding the vector jet.
        def cubic(v):
            return (mp.diff(lambda t:potential(base+t*v),0,3)/6+
                    k*mp.diff(lambda t:slopes(base+t*v,v),0)/2)
        force = J*mp.matrix([(cubic(W+unit[:,i])-cubic(W-unit[:,i]))/2-
                             cubic(unit[:,i]) for i in range(8)])
        Z = mp.lu_solve(2*g*unit-A,force)
        # Inhomogeneous flow: append one coordinate for exp(2*g*t).
        aug = mp.zeros(9)
        aug[:8,:8],aug[:8,8],aug[8,8] = A,force,2*g
        gain = mp.expm(mp.log(2)/g*aug)
        assert mp.norm(gain[:8,:8]*Z+gain[:8,8]-4*Z)<mp.mpf("1e-60")
        square = inner(split(W)[0],split(W)[0])
        response = mp.fdot(L,gain[:8,8])/2
        field = mp.fdot(L,Z)
        return {name:mp.nstr(mp.re(value),17) for name,value in
                dict(rate=g,square=square,field=field,observed=field+square,
                     driven=response,linear=square+field-response,
                     spectral=(mp.inverse(V)*Z)[idx]/(mp.inverse(V)*W)[idx]).items()}

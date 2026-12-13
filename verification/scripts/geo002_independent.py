"""Independent numerical regression: polarize the energy, not the block formulas."""
import mpmath as mp


def audit(params, theory, blocks):
    with mp.workdps(85):
        def val(name):
            return mp.mpf(str(params[name]))

        masses = [mp.mpf(str(x)) for x in params["family_masses"]]
        M = mp.diag(masses)+val("k_lock")*(mp.eye(3)-mp.ones(3)/3)
        vals, vecs = mp.eigsy(M)
        u = vecs[:,0]
        e = mp.mpf(theory["model"]["inserted_parameters"]["epsilon"])
        lam,gam = val("lambda"),val("gamma")
        charge2 = -3*lam/(4*gam)
        base = val("r")+vals[0]
        def eff(y):
            d = charge2-2*y*y
            return base*d/2+lam*d*d/4+gam*d**3/6+y*y/2+y**4/4-e*d*y
        r = mp.findroot(lambda y: mp.diff(eff,y), (0,mp.mpf(".25")))
        p = charge2-2*r*r
        mu = (1+r*r-e*p/r)/2
        center = u*mp.sqrt(p)
        pauli = [mp.matrix(z) for z in ([[0,1,0],[1,0,0],[0,0,0]],
                    [[0,-1j,0],[1j,0,0],[0,0,0]], [[1,0,0],[0,-1,0],[0,0,0]])]
        inner = lambda v,w: mp.re(mp.fdot(v,w,conjugate=True))

        def energy(v,z):
            d,zz = inner(v,v),abs(z)**2
            return ((val("r")-mu)*d/2+inner(v,M*v)/2 + lam*d*d/4 + gam*d**3/6
                    + (mp.mpf(".5")-mu)*zz+zz**2/4-e*mp.re(z.conjugate()*mp.fdot(v,v)))

        step = mp.mpf("1e-22")
        origin = energy(center,r)
        def second(vec):
            v = mp.matrix([vec[j]+1j*vec[j+4] for j in range(3)])
            z = vec[3]+1j*vec[7]
            local = (energy(center+step*v,r+step*z)+energy(center-step*v,r-step*z)
                     -2*origin)/step**2
            grad = val("Z")*inner(v,v)
            for T in pauli:
                J = 2*inner(center,T*v)
                K = J-inner(center,T*center)*2*inner(center,v)/(p+val("rho_regularizer"))
                a,b = val("alpha_X")*J,val("beta_X")*K
                grad += (val("cJJ")*a*a+2*val("cJK")*a*b+val("cKK")*b*b)/(
                    val("M_X")**2+val("classii_mass_regularizer"))
            return mp.matrix([local,grad,val("Y")*inner(v,v)])
        eye = mp.eye(8)
        diagonal = [second(eye[:,j]) for j in range(8)]
        forms = [mp.zeros(8) for _ in range(3)]
        for j in range(8):
            for k in range(j+1):
                d = diagonal[j] if j==k else (second(eye[:,j]+eye[:,k])-diagonal[j]-diagonal[k])/2
                for i,H in enumerate(forms):
                    H[j,k] = H[k,j] = d[i]
        J = mp.zeros(8)
        for j in range(4):
            J[j,j+4],J[j+4,j] = 1,-1
        results = {}
        for n, b in blocks.items():
            h = n*(2*mp.pi/val("Lx"))**2
            A = J*(forms[0]+h*forms[1]+h**2*forms[2])
            vals, V = mp.eig(A)
            bands = b["endpoints_millionths"]
            indices = []
            for j,value in enumerate(vals):
                z = -value**2*10**6
                assert abs(mp.im(z)) < mp.mpf("1e-21")
                indices.append(next(i for i in range(4) if bands[i]<mp.re(z)<bands[i+1]))
                if mp.re(value)>mp.mpf("1e-10"):
                    assert abs(mp.fdot(u,V[:3,j]))>mp.mpf("1e-6")
                    assert abs(V[3,j])>mp.mpf("1e-6")
            assert sorted(indices)==[0,0,1,1,2,2,3,3]
            results[str(n)] = "paired spectrum agrees"
        return results

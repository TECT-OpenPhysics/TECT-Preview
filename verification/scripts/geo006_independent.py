"""GEO006: independent angular extrema and time replay. Scalar Hessian adapted from R-596."""
import mpmath as mp


def audit(params, theory, inputs):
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
        beta = mp.mpf(inputs["beta"])
        eta = mp.mpf(inputs["eta"])
        alpha = mp.sqrt(1-2*beta**2)
        c = mp.sqrt(mp.mpf(3)/8)
        correction = mp.findroot(lambda t: result["pairing"]*t*(a-t)
                                 +eta**2*result["energy"],0)
        result["correction"] = correction
        # Unscaled angular signal in units of initial RMS. Use the full
        # eight-dimensional complex propagator, not the squared block.
        rates, basis = mp.eig(A8)
        left, right = L.T*basis, mp.lu_solve(basis, V)

        def displacement(t):
            return mp.re(sum(left[j]*mp.exp(t*x)*right[j] for j,x in enumerate(rates)))

        def field(t, x, y, z):
            growing = mp.exp(data[2][1]*t)
            slow = mp.exp(data[4][1]*t)
            fast = 2*c*mp.cos(x)*(mp.cos(y)+mp.cos(z))+mp.cos(y)*mp.cos(z)
            axes = alpha*mp.cos(2*x)+beta*(mp.cos(2*y)+mp.cos(2*z))
            return (a*growing*fast+mp.sqrt(2)*((a-correction)*slow+correction/slow)*axes+
                    eta*displacement(t)*mp.cos(2*y)*mp.cos(2*z))

        def curvature(t):
            return -mp.diff(lambda y: field(t,0,y,mp.pi),mp.pi,2)

        grid = [time*i/128 for i in range(129)]  # discovery, not exhaustive proof
        values = [curvature(t) for t in grid]
        roots = [mp.findroot(curvature,(grid[j],grid[j+1]))
                 for j in range(len(grid)-1) if values[j]*values[j+1]<0]
        assert abs(displacement(time)-response)<mp.mpf("1e-65")
        angular = lambda s: field(time,0,s,s)
        # Find the first minimum on the joint escape path in actual angles.
        v = mp.findroot(lambda u:mp.diff(angular,u), (mp.pi-mp.mpf(".15"),mp.pi-mp.mpf(".08")))
        assert 0<v<mp.pi and mp.diff(angular,v,2)>0
        assert mp.diff(lambda u:field(time,u,v,v),0,2)<0
        assert mp.diff(lambda u:field(time,0,v+u,v-u),0,2)<0
        result.update(T=time, prominence=angular(mp.pi)-angular(v), radius=1+mp.cos(v))
        result.update({"zero_"+str(i):x for i,x in enumerate(roots)})
        return {key:mp.nstr(mp.re(x),32) for key,x in result.items()}

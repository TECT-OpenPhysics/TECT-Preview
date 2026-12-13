"""Independent high-precision two-shell real cosine energy and forced-flow regression."""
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

        # Direct third derivative of the scalar energy on a closed triad.
        # Wavevectors sum to zero, so each differentiated gradient pair
        # contributes minus the Euclidean dot product. No metric jets.
        def scalar(vectors, fields):
            def third(w):
                return mp.diff(lambda t:potential(base+t*w),0,3)
            a,b,c = fields
            d3 = (third(a+b+c)-third(a+b-c)-third(a-b+c)+third(a-b-c))/24
            for n in range(3):
                x,y = (n+1)%3,(n+2)%3
                vx,vy = fields[x],fields[y]
                def product(t):
                    q = base+t*fields[n]
                    return slopes(q,vx+vy)-slopes(q,vx)-slopes(q,vy)
                d3 -= k/2*mp.fdot(vectors[x],vectors[y])*mp.diff(product,0)
            return d3/2

        tr = [(1,1,0),(-1,0,1),(0,-1,-1)]
        rt = [(1,1,0),(1,-1,0),(-2,0,0)]
        for vectors in [tr,rt,[rt[0],rt[2],rt[1]]]:
            i,j,o = (sum(t*t for t in w) for w in vectors)
            A,go,_ = data[o]
            _,gi,X = data[i]
            _,gj,Y = data[j]
            freq = gi+gj
            src = J*mp.matrix([scalar(vectors,(X,Y,unit[:,m])) for m in range(8)])
            aug = mp.zeros(9)
            aug[:8,:8],aug[:8,8],aug[8,8] = A,src,freq
            D = mp.expm(time*aug)
            z = mp.lu_solve(freq*unit-A,src)
            assert mp.norm(D[:8,:8]*z+D[:8,8]-mp.exp(time*freq)*z)<mp.mpf("1e-60")
            label = f"{o}{i}{j}"
            result["C"+label] = ((mp.exp(time*freq)-mp.exp(time*go))*
                                 (mp.fdot(L,z)+inner(split(X)[0],split(Y)[0])))
            result["D"+label] = mp.fdot(L,D[:8,8])
        for key in "CD":
            result["A"+key] = 2*result[key+"222"]
            result["B"+key] = 4*result[key+"224"]+h*result[key+"422"]
        return {key:mp.nstr(mp.re(x),24) for key,x in result.items()}

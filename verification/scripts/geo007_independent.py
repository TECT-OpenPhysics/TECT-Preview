"""GEO007: independent angular and eight-dimensional Hamiltonian tests (R-597 scalar energy)."""
import mpmath as mp


def audit(params, theory, terminal):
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
            return J*H

        A = shell(k/2)
        roots, modes = mp.eig(A)
        j = min((j for j in range(8) if mp.im(roots[j])>0), key=lambda j: mp.im(roots[j]))
        omega = mp.im(roots[j])
        m = modes[:,j]/mp.fdot(L,modes[:,j])
        assert mp.norm(A*m-1j*omega*m)<mp.mpf("1e-65")
        # Independent real propagation; phase set at the midpoint of the original window.
        time = mp.mpf(terminal)
        init = mp.matrix([mp.re(x*mp.exp(-1j*omega*time/2)) for x in m])
        readout = lambda t: mp.fdot(L,mp.expm(A*t)*init)
        assert abs(readout(0)-readout(time))<mp.mpf("1e-68")
        assert abs(readout(time/2)-1)<mp.mpf("1e-68")
        # Test fixture only: spatial phase tangent and symmetry obstruction.
        # No finite-amplitude trajectory is inferred from this Fourier sample.
        angles = [2*mp.pi*j/13 for j in range(13)]
        magnitudes = []
        for i in range(1,4):
            def wave(x):
                return i*(mp.cos(x)+mp.sin(x))+mp.cos(2*x)
            def coeff(n):
                return sum(wave(x)*mp.exp(-1j*n*x) for x in angles)/len(angles)
            z, w = coeff(1), coeff(2)
            assert abs(mp.im(w*mp.conj(z)**2)-mp.mpf(i*i)/4)<mp.mpf("1e-65")
            magnitudes.append(abs(z))
            tilt = lambda x: i*mp.cos(x)*readout(0)
            assert abs(mp.diff(tilt,mp.pi,2)-i*readout(0))<mp.mpf("1e-65")
            assert abs(mp.diff(tilt,0,2)+i*readout(0))<mp.mpf("1e-65")
        assert magnitudes[0] < magnitudes[1] < magnitudes[2]
        return dict(omega=mp.nstr(omega,30), endpoint=mp.nstr(readout(time),30))

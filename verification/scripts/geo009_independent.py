"""GEO009 independent strong-divergence FFT/RK4 check. Not the interval proof."""
from fractions import Fraction
import numpy as np


def trajectory(P, parent, B, W, V, v, t, mu, beta):
    t, mu, beta = map(float, (t, mu, beta))
    N, steps = 18, 8
    axes = (-3,-2,-1)

    def fft(z):
        return np.fft.fftn(z, axes=axes, norm="forward")

    def inv(z):
        return np.fft.ifftn(z, axes=axes, norm="forward")

    def pair(z):
        z = np.asarray(z, dtype=float).reshape(8)
        return (z[:4]+1j*z[4:])[:,None,None,None]
    base, grow, slow = map(pair, (B,W,V))
    a,b,c,d,r,l = np.asarray(v, dtype=float).reshape(6)
    grid = np.arange(N)*2*np.pi/N
    X,Y,Z = np.meshgrid(np.cos(grid),np.cos(grid),np.cos(grid),indexing="ij")
    C,D = 2*X**2-1, 2*(Y**2+Z**2-1)
    s = np.sqrt(2)*(np.sqrt(1-2*beta**2)*C+beta*D)
    normal = base.copy()
    normal[3] *= 2
    field = grow*(a*X*(Y+Z)+b*Y*Z)+slow*(c*C+d*D)+r*(slow.conj()-slow)*s+l*normal
    nn = np.fft.fftfreq(N)*N
    n = np.array(np.meshgrid(nn,nn,nn,indexing="ij"))
    rad = np.rint(np.max(abs(n),axis=0))
    mask = rad <= np.array([2,2,2,4])[:,None,None,None]
    ik = 2j*np.pi*n/float(P["Lx"])
    ell = -(ik**2).sum(axis=0).real
    disp = ell*(P["Z"]+P["Y"]*ell)
    eps = float(Fraction(parent["model"]["inserted_parameters"]["epsilon"]))
    masses = np.array(P["family_masses"])[:,None,None,None]
    al,be = P["alpha_X"],P["beta_X"]
    den = P["M_X"]**2+P["classii_mass_regularizer"]
    aa,ab,bb = P["cJJ"]*al**2/den,P["cJK"]*al*be/den,P["cKK"]*be**2/den
    q = fft(field)*mask

    def rhs(u):
        z = base+t*inv(u)
        psi, chi = z[:3], z[3]
        x,y = psi[:2]
        p = (abs(psi)**2).sum(axis=0)
        xy = 2*x.conj()*y
        h = np.array([xy.real,xy.imag,abs(x)**2-abs(y)**2])
        reg = p+P["rho_regularizer"]
        m = h/reg
        grad = inv(ik[:,None]*fft(np.concatenate((h,p[None])))).real
        j, dp = grad[:,:3], grad[:,3]
        k = j-m*dp[:,None]
        bflux = ab*j+bb*k
        fh = aa*j+ab*k+bflux
        fp = -(m*bflux).sum(axis=1)
        f = np.concatenate((fh,fp[:,None]),axis=1)
        div = inv((ik[:,None]*fft(f)).sum(axis=0)).real
        extra = (bflux*dp[:,None]).sum(axis=0)/reg
        hx,hy,hz = -div[:3]-extra
        hp = -div[3]+(m*extra).sum(axis=0)
        G = (P["r"]-mu+masses+P["lambda"]*p+P["gamma"]*p**2+2*hp)*psi
        G += P["k_lock"]*(psi-psi.mean(axis=0))-2*eps*chi*psi.conj()
        G[0] += 2*((hx-1j*hy)*y+hz*x)
        G[1] += 2*((hx+1j*hy)*x-hz*y)
        R = (1-2*mu+abs(chi)**2)*chi-eps*(psi**2).sum(axis=0)
        out = fft(np.concatenate((G,R[None])))/t
        out[:3] += disp*u[:3]
        return -1j*mask*out

    def readout(u):
        p = inv(u[:3])
        density = (2*(base[:3].conj()*p).real+t*abs(p)**2).sum(axis=0)
        yy = inv(-n[1]**2*fft(density)).real[0,N//2,N//2]
        return float(yy),float(density.std())

    result = {0:readout(q)}
    dt = 1/steps
    for i in range(1,20*steps+1):
        u1 = dt*rhs(q)
        u2 = dt*rhs(q+u1/2)
        u3 = dt*rhs(q+u2/2)
        u4 = dt*rhs(q+u3)
        q += (u1+2*u2+2*u3+u4)/6
        if i in (18*steps,19*steps,20*steps):
            result[i//steps] = readout(q)
    return result

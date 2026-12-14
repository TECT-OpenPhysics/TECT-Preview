"""Independent Pauli moment collocation, flux divergence, RK4 and polynomial extrema.
Approximate guard only; does not certify a global connecting saddle.
"""
from fractions import Fraction
from itertools import product

import numpy as np
from numpy.polynomial import chebyshev as ch


def audit(P,parent,B,W,V,v,t,mu,beta,step):
    t,mu,beta = map(float,(t,mu,beta))

    def pair(z):
        z=np.asarray(z,float)
        return z[:4]+1j*z[4:]

    base,W,V=map(pair,(B,W,V))
    m=9
    theta=(np.arange(m)+.5)*np.pi/m
    freq=np.arange(m)
    D=-np.sin(np.outer(theta,freq))*(2*np.pi*freq/P["Lx"])
    D=D@np.linalg.inv(np.cos(np.outer(theta,freq)))
    ns=np.array([x for x in product(range(5),repeat=3) if sum(x)%2==0])
    order=ns.max(1)<=2
    pt=np.indices((m,)*3).reshape(3,-1).T
    C=np.cos(theta[pt][:,None]*ns[None]).prod(2)
    projection=C.T/(C*C).sum(0)[:,None]
    X,Y,Z=np.cos(theta[pt]).T
    a,b,c,d,r,l=np.asarray(v,float)
    F,G=2*X*X-1,2*(Y*Y+Z*Z-1)
    s=np.sqrt(2)*(np.sqrt(1-2*beta**2)*F+beta*G)
    normal=base.copy()
    normal[3]*=2
    init=(a*X*(Y+Z)+b*Y*Z)[:,None]*W+(c*F+d*G)[:,None]*V+r*s[:,None]*(V.conj()-V)+l*normal
    q=projection@init
    q[~order,:3]=0
    ell=(ns*ns).sum(1)*(2*np.pi/P["Lx"])**2
    disp=ell*(P["Z"]+P["Y"]*ell)
    eps=float(Fraction(parent["model"]["inserted_parameters"]["epsilon"]))
    masses=np.asarray(P["family_masses"])
    al,be=P["alpha_X"],P["beta_X"]
    den=P["M_X"]**2+P["classii_mass_regularizer"]
    aa,ab,bb=P["cJJ"]*al**2/den,P["cJK"]*al*be/den,P["cKK"]*be**2/den

    def apply(H,w,i):
        z=w.reshape(m,m,m,4).swapaxes(i,2)
        return (H@z).swapaxes(i,2).reshape(-1,4)

    def rhs(u):
        z=base+t*(C@u)
        psi,chi=z[:,:3],z[:,3]
        x,y=psi.T[:2]
        p=(abs(psi)**2).sum(1)
        xy=2*x.conj()*y
        h=np.stack([xy.real,xy.imag,abs(x)**2-abs(y)**2,p],1)
        reg=p[:,None]+P["rho_regularizer"]
        ratio=h[:,:3]/reg
        force=0
        for i in range(3):
            grad=apply(D,h,i)
            j,dp=grad[:,:3],grad[:,3:]
            k=j-ratio*dp
            bflux=ab*j+bb*k
            flux=np.concatenate([aa*j+ab*k+bflux,-(ratio*bflux).sum(1,keepdims=True)],1)
            extra=bflux*dp/reg
            force+=apply(D.T,flux,i)+np.concatenate([-extra,(ratio*extra).sum(1,keepdims=True)],1)
        hx,hy,hz,hp=force.T
        G=(P["r"]-mu+masses+(P["lambda"]*p+P["gamma"]*p**2+2*hp)[:,None])*psi
        G+=P["k_lock"]*(psi-psi.mean(axis=1,keepdims=True))-2*eps*chi[:,None]*psi.conj()
        G[:,0]+=2*((hx-1j*hy)*y+hz*x)
        G[:,1]+=2*((hx+1j*hy)*x-hz*y)
        R=(1-2*mu+abs(chi)**2)*chi-eps*(psi**2).sum(1)
        out=projection@np.column_stack([G,R])/t
        out[:,:3]+=disp[:,None]*u[:,:3]
        out[~order,:3]=0
        return -1j*out

    def read(u):
        psi=(C@u)[:,:3]
        rho=projection@(2*(base[:3].conj()*psi).real+t*abs(psi)**2).sum(1)
        peak=(-1.)**(ns[:,1]+ns[:,2])
        H=-(peak*rho)@(ns**2)
        def drop(coeff):
            roots=ch.chebroots(ch.chebder(coeff))
            vals=[-1.,1.]+[r.real for r in roots if abs(r.imag)<1e-8 and abs(r.real)<=1]
            heights=ch.chebval(np.array(vals),coeff)
            i=np.argmin(heights)
            return float(peak@rho-heights[i]),float(vals[i])
        axis=np.bincount(ns[:,0],weights=rho*peak)
        diag=(np.bincount(ns[:,1]+ns[:,2],weights=rho,minlength=9)+
              np.bincount(abs(ns[:,1]-ns[:,2]),weights=rho,minlength=9))/2
        return (float(H[0]),float(H[1]),*drop(diag),*drop(axis))

    data={}
    for i in range(1,224*step+1):
        k1=rhs(q)/step
        k2=rhs(q+k1/2)/step
        k3=rhs(q+k2/2)/step
        k4=rhs(q+k3)/step
        q+=(k1+2*k2+2*k3+k4)/6
        if i%step==0 and i//step in (32,36,120,180,216,218,219,224):
            data[i//step]=read(q)
    return data

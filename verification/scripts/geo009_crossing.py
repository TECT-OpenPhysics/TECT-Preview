"""GEO009: fixed-cutoff first crossing. Arb balls certify; floats only propose."""
import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
from flint import arb as R, arb_mat as Mat, ctx
from geo002_growth import digest, harness

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = "strategy/physical-candidates/T-055-GEO-009-contract-v1.json"
PIN = "aa220f7141c00315d9ea7a7882add85880b76013ea3b118cfb724766beebc0c2"
RUN = ROOT / "claims/C6-SPACETIME-SIGNATURE/runs/2026-12-14-geo009.json"
ctx.prec = 160
config = json.loads((ROOT/CONTRACT).read_text())
assert __debug__ and digest(ROOT/CONTRACT) == PIN
for path, h in config["source_sha256"].items():
    assert digest(ROOT/path) == h
old = json.loads((ROOT/"strategy/physical-candidates/T-055-GEO-008-contract-v1.json").read_text())
for path, h in old["source_sha256"].items():
    assert digest(ROOT/path) == h


def source(suffix):
    return json.loads((ROOT/next(p for p in old["source_sha256"] if p.endswith(suffix))).read_text())


P = source("production_functional_manifest.json")["parameters"]
parent = source("TECT-EXCH-001-contract-v1.json")
t = R("0.00000006")
z0 = R(0)
one = R(1)
sq2 = R(2).sqrt()
A = np.array
val = lambda name: R(str(P[name]))
l, g, lock = map(val, ("lambda","gamma","k_lock"))
eps = one/16
assert parent["model"]["inserted_parameters"] == {"epsilon":"1/16","u":"1","omega":"1"}
floor = val("rho_regularizer")
den = val("M_X")**2+val("classii_mass_regularizer")
a = val("cJJ")*val("alpha_X")**2/den
b = val("cJK")*val("alpha_X")*val("beta_X")/den
c = val("cKK")*val("beta_X")**2/den
pi8 = 2*R.pi()/val("Lx")
I3 = np.eye(3,dtype=int).astype(object)
D = A([R(str(x))+lock for x in P["family_masses"]])
M = np.diag(D)-lock/3
T = []
for j in range(3):
    U = np.zeros((6,6),object)
    if j==1:
        U[0,4]=U[4,0]=1
        U[1,3]=U[3,1]=-1
    for i in (0,3):
        if j==0:
            U[i,i+1]=U[i+1,i]=1
        if j==2:
            U[i,i]=1
            U[i+1,i+1]=-1
    T.append(U)


def bisect(f, x, y, steps):
    # Bracket inputs, not assumed roots. Uniqueness inherited from R-593/599.
    x,y = R(x),R(y)
    sign = 1 if f(x)>0 else -1
    assert sign*f(x)>0>sign*f(y)
    for _ in range(steps):
        m=(x+y)/2
        if sign*f(m)>0:
            x=m
        else:
            assert sign*f(m)<0
            y=m
    return x.union(y)


mass = bisect(lambda x: Mat((M-I3*x).tolist()).det(),".02811",".02812",114)
u = one/(D-mass)
u = u/(u@u).sqrt()
S = -3*l/(4*g)
def mu0(y):
    p=S-2*y*y
    return val("r")+mass+l*p+g*p*p-2*eps*y
r = bisect(lambda y:(1+y*y-2*mu0(y))*y-eps*(S-2*y*y),".11757",".11758",85)
p = S-2*r*r
mu = mu0(r)
U = u*p.sqrt()
B = A([*U,r,z0,z0,z0,z0])
nq = B.copy()
nq[3] *= 2
q = A([*U,z0,z0,z0])
G = np.zeros((6,6),object)
for TT in T:
    j = 2*TT@q
    k = j-q*((q@j)/(p+floor))
    G += a*np.outer(j,j)+b*(np.outer(j,k)+np.outer(k,j))+c*np.outer(k,k)

def block(m):
    wave = pi8**2*m
    X,Y = [np.zeros((4,4),object) for _ in range(2)]
    for i,H in enumerate((X,Y)):
        H[:3,:3] = M+I3*(wave*(val("Z")+val("Y")*wave)-mass)+G[i*3:i*3+3,i*3:i*3+3]*wave
        H[:3,3]=H[3,:3]=U*(-2*eps)
        H[3,3]=1+(3-2*i)*r*r-2*mu
    X[:3,:3] += np.outer(U,U)*(2*(l+2*g*p))
    Y[:3,:3] += I3*(4*eps*r)
    return X,Y


def growing(m,lo,hi):
    X,Y=block(m)
    I=np.eye(4,dtype=int).astype(object)
    rate=bisect(lambda x:Mat((Y@X+I*x).tolist()).det(),lo,hi,60).sqrt()
    mat=Y@X+I*(rate**2)
    mat[2]=2*nq[:4]
    mat[2,3]=z0
    x=A(Mat(mat.tolist()).solve(Mat([[0],[0],[1],[0]])).entries())
    y=-(X@x)/rate
    return np.r_[x,y], x@X@x-y@Y@y, rate


W,_,g2=growing(2,".000200",".000201")
V,p4,g4=growing(4,".000193",".000195")
beta=R(old["inputs"]["beta"])
alpha=(1-2*beta*beta).sqrt()
u0=A([R(3).sqrt()/2,one/sq2,alpha,beta])

ix=A([n for n in product(range(3),repeat=3) if sum(n)%2==0])
jx=np.vstack([ix,A([n for n in product(range(5),repeat=3) if sum(n)%2==0 and max(n)>2])])
L=len(ix)
psi=[0,1,2,4,5,6]
chi=[3,7]
i2=list(map(tuple,ix))
wn=[one/(2**sum(int(j!=0) for j in row)) for row in jx]
wt=A(wn)


def grid(m):
    th = [(2*j+1)*R.pi()/(2*m) for j in range(m)]
    cp = [[(x*j).cos() for j in range(5)] for x in th]
    sp = [[-(x*j).sin()*j*pi8 for j in range(3)] for x in th]
    rows=[]
    deriv=[[],[],[]]
    for pt in product(range(m),repeat=3):
        rows.append([cp[pt[0]][i]*cp[pt[1]][j]*cp[pt[2]][k] for i,j,k in jx])
        for d in range(3):
            i,j,k=pt[d],pt[(d+1)%3],pt[(d+2)%3]
            deriv[d].append([sp[i][a]*cp[j][b]*cp[k][c] for a,b,c in np.roll(ix,-d,axis=1)])
    return Mat([row[:L] for row in rows]),Mat(rows),[Mat(z) for z in deriv]


def lifts(v):
    a1,b1,c1,d1,rr,ll=v
    D=np.full((len(jx),8),z0,object)
    D[0]=nq*ll
    for j in ((1,0,1),(1,1,0)):
        D[i2.index(j)]=W*a1
    D[i2.index((0,1,1))]=W*b1
    for j in ((2,0,0),(0,2,0),(0,0,2)):
        k=i2.index(j)
        D[k]=V*(c1 if j[0] else d1)
        D[k,4:]-=V[4:]*(2*sq2*rr*(alpha if j[0] else beta))
    return D


def dot(x,y):
    return (x*y).sum(-1)


def wnorm(D):
    return sum(sum(x.abs_upper()**2 for x in row).sqrt() for row in D)


def act(F,x):
    return A((F*Mat(x.tolist())).tolist())


def pauli(i,x):
    if i==0:
        return x[:,[1,0,2,4,3,5]]*[1,1,0,1,1,0]
    if i==1:
        return x[:,[4,3,2,1,0,5]]*[1,-1,0,-1,1,0]
    return x*[1,-1,0,1,-1,0]


def col(x):
    return x[:,None]


def nonlinear(D,s,need_energy=False):
    # Nonquadratic energy divided by s^2 and its gradient in displacement D.
    C,H,ds=nodes
    x=act(C,D[:L,psi])
    y=act(H,D[:,chi])
    z=q+s*x
    d1=2*dot(q,x)
    xx=dot(x,x)
    dp=d1+s*xx
    yy=dot(y,y)
    dy=2*r*y[:,0]+s*yy
    Sx=dot(x[:,:3],x[:,:3])-dot(x[:,3:],x[:,3:])
    Sy=2*dot(x[:,:3],x[:,3:])
    ad=l+2*g*p
    gx=s*(col(dp*ad)*x+col(xx*ad)*q+col(g*dp*dp)*z)
    gx-=2*s*eps*(col(y[:,0])*x*[1,1,1,-1,-1,-1]+col(y[:,1])*x[:,[3,4,5,0,1,2]])
    gy=s*(col(dy)*y+col(yy)*[r,0]-eps*np.stack((Sx,Sy),1))
    if need_energy:
        E=s*(ad/4*xx*(d1+dp)+g/6*dp*dp*dp+yy*(2*r*y[:,0]+dy)/4-eps*(y[:,0]*Sx+y[:,1]*Sy))

    out=np.full(D.shape,z0,object)
    inv=one/(p+floor+s*dp)
    for dF in ds:
        dx=act(dF,D[:L,psi])
        h0=2*dot(q,dx)
        dh=2*s*dot(x,dx)
        h=h0+dh
        flux=0
        for j,Tj in enumerate(T):
            u=Tj@q
            tx=pauli(j,x)
            f0=(q@u)/(p+floor)
            df=s*(2*dot(u,x)+s*dot(x,tx)-f0*dp)*inv
            ratio=f0+df
            J0=2*dot(u,dx)
            dJ=2*s*dot(tx,dx)
            K0=J0-f0*h0
            dK=dJ-f0*dh-df*h
            J,K=J0+dJ,K0+dK
            v=b*J+c*K
            w=a*J+b*K+v
            projected=u+s*tx-col(ratio)*z
            gx+=2*s*(col(w)*pauli(j,dx)-col(v*ratio)*dx-col(v*h*inv)*projected)
            dv=b*dJ+c*dK
            dw=a*dJ+b*dK+dv
            flux+=2*(col(dw)*u+s*col(w)*tx-col(dv*f0+v*df)*q-s*col(v*ratio)*x)
            if need_energy:
                E+=(a*dJ*(J+J0)+c*dK*(K+K0))/2+b*(dJ*K+J0*dK)
        out[:L,psi]+=act(dF.transpose(),flux)
    out[:L,psi]+=act(C.transpose(),gx)
    out[:,chi]=act(H.transpose(),gy)
    return (out/len(x),sum(E)/len(x)) if need_energy else out/(len(x)*col(wt))


# One contraction for the branch from zero through the chosen radius.
unit=np.eye(6,dtype=int).astype(object)*one
lift=A([lifts(v) for v in unit])
X0=block(0)[0]
charge=nq@nq
nenergy=nq[:4]@X0@nq[:4]
basis=[i2.index(j) for j in ((1,1,0),(0,1,1),(2,0,0),(0,2,0))]
def restoration(v,s):
    D=lifts(v)
    C=nodes[0]
    Z=act(C,D[:L,psi])
    GN,E=nonlinear(D,s,True)
    V4=(one/sq2)*(alpha*v[2]+2*beta*v[3])
    rr,ll=v[-2:]
    F=list(v[:4]-u0+s*act(C.transpose(),col(dot(Z,Z)))[basis,0]/C.nrows()/wt[basis])
    F.append(ll+sum(wt*(dot(D,D)+dot(D[:,chi],D[:,chi])))*s/(2*charge))
    F.append((p4*rr*(V4-rr)+nenergy*ll*ll/2+E)/(p4/sq2))
    jac=[]
    for k,Lk in enumerate(lift):
        zk=act(C,Lk[:L,psi])
        df=list(unit[k,:4]+2*s*act(C.transpose(),col(dot(Z,zk)))[basis,0]/C.nrows()/wt[basis])
        df.append(unit[k,5]+sum(wt*(dot(D,Lk)+dot(D[:,chi],Lk[:,chi])))*s/charge)
        df.append((p4*(unit[k,4]*(V4-2*rr)+rr/sq2*(unit[k,2]*alpha+2*unit[k,3]*beta))
                   +nenergy*ll*unit[k,5]+(Lk*GN).sum())/(p4/sq2))
        jac.append(df)
    return A(F)[[0,1,2,3,5,4]], A(jac).T[[0,1,2,3,5,4]]


nodes=grid(9)
center=np.r_[u0,z0,z0]
width=A([R(s) for s in (".032",".025",".013",".011",".001",".04")])

def initial():
    s=z0.union(t)
    box=center+A([R(0,x) for x in width])
    assert wnorm(lifts(box))<2000 and all(wnorm(lifts(v))<2000 for v in unit)
    # Bound D and H alias even after scaling, using s <= t and w <= 2000 s.
    hv=R(".002")*(20000*t)**9/(t*t)/abs(p4/sq2)
    err=R("1e-15")
    assert 9*hv < err
    J=restoration(box,s)[1]
    assert all(((abs(J-unit)+err)@width)/width<R(".08"))
    assert all((abs(restoration(center,s)[0])+err)/width<R(".82"))
    v=center.copy()
    for _ in range(4):
        F,J0=restoration(v,t)
        v=A([x.mid() for x in v-A(Mat(J0.tolist()).solve(Mat([[x] for x in F])).entries())])
    assert all(abs(v-center)<width)
    residual=abs(restoration(v,t)[0])
    residual[4]+=hv
    rad=R("1e-13")
    assert all(residual/width<rad*R(".92"))
    return v+A([R(0,x*rad) for x in width])

blocks=[block(int(x@x)) for x in ix]
lin=[]
for i in range(len(jx)):
    X,Y=blocks[i] if i<L else (np.diag([0,0,0,1+3*r*r-2*mu]),np.diag([0,0,0,1+r*r-2*mu]))
    lin.append(np.block([[X*0,Y],[-X,Y*0]]))
lin=A(lin)


def rotate(Z):
    return np.concatenate((Z[:,4:],-Z[:,:4]),1)


def velocity(z):
    return (lin@z[:,:,None])[:,:,0]+rotate(nonlinear(z,one))


# Floating proposals only. No assumption on accuracy enters the certificate.
def fp(x):
    return np.asarray(x,float)


def floating():
    C,H,ds=nodes
    C,H=fp(C.tolist()),fp(H.tolist())
    ds=fp([m.tolist() for m in ds])
    tt,Q=fp(T),fp(q)
    I=fp(lin)
    a1,b1,c1=map(float,(a,b,c))
    w=fp(wt)
    e,d,hh,ad=map(float,(eps,p+floor,g,l+2*g*p))
    u=float(r)
    def run(D):
        x=C@D[:L,psi]
        y=H@D[:,chi]
        z=Q+x
        xx,yy=dot(x,x),dot(y,y)
        dp,dy=2*x@Q+xx,2*u*y[:,0]+yy
        sx=dot(x[:,:3],x[:,:3])-dot(x[:,3:],x[:,3:])
        sy=2*dot(x[:,:3],x[:,3:])
        gx=col(dp*ad)*x+col(xx*ad)*Q+col(hh*dp**2)*z
        gx-=2*e*(col(y[:,0])*x*[1,1,1,-1,-1,-1]+col(y[:,1])*x[:,[3,4,5,0,1,2]])
        gy=col(dy)*y+col(yy)*[u,0]-e*np.stack((sx,sy),1)
        out=np.zeros_like(D)
        dx=ds@D[:L,psi]
        h0=2*dot(Q,dx)
        dh=2*dot(x,dx)
        h=h0+dh
        flux=0
        for TT in tt:
            v0=TT@Q
            tx=x@TT
            f0=Q@v0/d
            df=(2*x@v0+dot(x,tx)-f0*dp)/(d+dp)
            ratio=f0+df
            J0=2*dx@v0
            dJ=2*dot(tx,dx)
            K0=J0-f0*h0
            dK=dJ-f0*dh-df*h
            J,K=J0+dJ,K0+dK
            v=b1*J+c1*K
            z1=a1*J+b1*K+v
            gx+=2*((z1[:,:,None]*(dx@TT)).sum(0)-((v*ratio)[:,:,None]*dx).sum(0)
                   -col((v*h/(d+dp)).sum(0))*(v0+tx-col(ratio)*z))
            dv=b1*dJ+c1*dK
            dw=a1*dJ+b1*dK+dv
            flux+=2*(dw[:,:,None]*v0+z1[:,:,None]*tx-(dv*f0+v*df)[:,:,None]*Q-(v*ratio)[:,:,None]*x)
        out[:L,psi]=C.T@gx+(ds.transpose(0,2,1)@flux).sum(0)
        out[:,chi]=H.T@gy
        return (I@D[:,:,None])[:,:,0]+rotate(out/(len(x)*col(w)))
    return run


def proposal(start,half,n):
    run=floating()
    D=np.cos(np.pi*np.outer(np.arange(n+1),np.arange(n+1))/n)
    E=np.linalg.inv(D)
    coeff=np.zeros((n+1,start.size))
    coeff[0]=start.ravel()
    for _ in range(41):
        rhs=E@A([run(row.reshape(start.shape)).ravel() for row in D@coeff])
        step=np.polynomial.chebyshev.chebint(rhs[:-1],lbnd=-1,scl=half,axis=0)
        step[0]+=start.ravel()
        if np.max(abs(step-coeff))<2e-19:
            break
        coeff=step
    # Suppress insignificant proposal noise; validated with the same residual test.
    coeff[abs(coeff)<1e-23]=0
    return coeff

def deriv(C):
    b=np.full_like(C,z0)
    for j in range(len(C)-2,-1,-1):
        b[j]=2*(j+1)*C[j+1]
        if j+2<len(C):
            b[j]+=b[j+2]
    b[0]=b[0]/2
    return b


def dct(n):
    cs=[(R.pi()*j/n).cos() for j in range(2*n)]
    return A([[cs[i*j%(2*n)] for j in range(n+1)] for i in range(n+1)])


def mat_apply(D,C):
    return act(Mat(D.tolist()),C.reshape(len(C),-1)).reshape((len(D),*C.shape[1:]))


def errmax(m):
    return max(x.abs_upper() for x in m)


def certify(C,half):
    n=len(C)-1
    bounds=A([wnorm(z) for z in C])
    size=sum(bounds)
    weighted=sum(x*4**i for i,x in enumerate(bounds))
    assert size<R(".00025") and weighted<R(".001"),(size,weighted)
    nodes1=dct(n)
    Z=mat_apply(nodes1,C)
    Zp=mat_apply(nodes1,deriv(C))/half
    residual=errmax(wnorm(y-velocity(x)) for x,y in zip(Z,Zp))
    alias=R(".1")*R(".003")**8
    tail=8*weighted**2/4**(n+1)
    error=R(2*n).sqrt()*(residual+alias)+tail
    print("residual",float(residual),"defect",float(error),flush=True)
    assert error<R("1e-16")
    return error


def paths(v):
    D=lifts(v)*t
    err=z0
    for j in range(5):
        guess=proposal(fp(D),2,22)
        C=A([[R(float(x)) for x in row] for row in guess]).reshape(len(guess),*D.shape)
        # Match the preserved even and y/z subspace exactly.
        for m,idx in enumerate(jx):
            k=list(map(tuple,jx)).index(tuple(idx[[0,2,1]]))
            if m>k:
                C[:,m]=C[:,k]
        C[:,L:,psi]=z0
        err+=wnorm(D-sum(row*(-1)**k for k,row in enumerate(C)))
        residual=certify(C,2)
        err=(err+4*residual)*R(".12").exp()
        print("error",j,float(err),flush=True)
        assert err<R("1e-14")
        D=C.sum(0)
        yield C


def product_rule():
    # Real cosine-product multiplication: sum and difference each have half weight.
    proj=np.full((len(jx),L*L),z0,object)
    ids={tuple(x):i for i,x in enumerate(jx)}
    for i,x in enumerate(ix):
        for j,y in enumerate(ix):
            for sg in product((-1,1),repeat=3):
                proj[ids[tuple(abs(x+y*sg))],L*i+j]+=one/8
    return proj


projection=product_rule()


def density(C):
    n=2*(len(C)-1)
    D=dct(n)
    Z=mat_apply(D[:,:len(C)],C)[:,:L,psi]
    proj=projection
    vals=A([(row@row.T).ravel() for row in Z])
    coeff=act(Mat(proj.tolist()),vals.T).T
    coeff[:,:L]+=2*(Z@q)
    coeff[:,0]=z0  # centered
    coeff[[0,n],:]=coeff[[0,n],:]/2
    f=mat_apply(D,coeff)*2/n
    f[[0,n],:]=f[[0,n],:]/2
    return f/t


def region(C,m,rad):
    # Direct range for Chebyshev terms, cap absolute variations by 2.
    y=[one,m]
    for j in range(2,len(C)):
        y.append(2*m*y[-1]-y[-2])
    E=A([R(0,min(one*2,(rad*j*j).abs_upper())) for j in range(len(C))])
    return (A(y)+E)@C


sites=A([[1,1,1],[1,-1,-1],[1,1,-1]])
signs=(sites[:,None,:]**jx).prod(-1).astype(object)
hessian=-signs[:,None,:]*((jx**2).T.astype(object))

def geometry(f,j):
    # All coefficient errors below are sums (cosine l1); not per-mode tolerances.
    fp1=deriv(f)/2
    scale=R("1e-14")/t
    slope=4*scale
    curv=R(0,16*scale)
    guard=R(0,16*slope)
    def ctest(row):
        hm=hessian@row+curv
        a1=hm[1,1]
        q2=[]
        for k in (0,1):
            n=jx[:,k].astype(object)**2
            i=list(map(tuple,jx)).index(tuple(2*x for x in np.eye(3,dtype=int)[k]))
            q2.append(4*(row[i]+abs(row[i]))-abs(row)@(n*(n-1))/3-80*scale)
        assert all(x>0 for x in q2),q2
        assert all(hm[0]<0) and hm[1,0]<0 and hm[2,2]>0,hm
        return a1
    for k in range(64):
        m=R(2*k+1)/64-1
        row=region(f,m,one/64)
        dy=region(fp1,m,one/64)
        h=ctest(row)
        dH=hessian[1,1]@dy+guard
        grow=dot(wt*row,dy)-scale*errmax(dy)-slope*(errmax(row)+scale)
        assert grow>0,(j,k,grow)
        if j<4:
            assert h>0,(j,k,h)
        else:
            assert dH<R('-.0008'),(j,k,dH)



def constants():
    # Positive series majorants (note, section 4). Strict rational test budgets.
    assert R(".171")<p<R(".172") and p.sqrt()<R(".415") and r<R(".118")
    assert a<R(".0045") and b<R(".001875") and c<R(".002344")
    assert 2*pi8<R(".786")
    for H in lin:
        # Logarithmic norm: symmetric block from X-Y. Bound via the note,
        # and check the full norm by symmetric row sums for the derivative estimate.
        assert all(abs(H).sum(1)<R("3.9"))
    v=4*p*(a+2*b+c)
    assert v<R(".00730")
    assert abs(4*eps*r)<R(".0295") and abs(-4*eps*r+2*(l+2*g*p)*p)<R(".0295")
    assert R(".0295")+12*pi8*pi8*v<R(".044") and 2*r*r<R(".044")
    q0,r0=R(".415"),R(".118")
    def major(x):
        y=q0+x
        z=r0+x
        u=R(".786")*x
        i=one/(R(".171")-2*q0*x-x*x)
        j=2*y*u
        k=j*(1+y*y*i)
        f=a*j+b*k
        h=b*j+c*k
        cur=18*(f*u+h*(u+y*j*i+y*y*u*i+y**3*j*i*i)
                +R(".786")*(f*y+h*(y+y**3*i)))
        return (cur+abs(l)*y**3+g*y**5+2*eps*y*z+z**3+eps*y*y,
                cur,9*(f*j+h*k)/2)
    _,current,energy=major(R(".1"))
    assert current<R(".1") and energy<R(".002")
    j=2*q0*R(".786")
    k=j*(1+q0*q0/R(".171"))
    grad=18*R(".786")*((a*j+b*k)*q0+(b*j+c*k)*(q0+q0**3/R(".171")))
    first=grad+3*abs(l)*q0**2+5*g*q0**4+2*eps*(q0+r0)+3*r0**2+2*eps*q0
    x=R(".005")
    assert (major(x)[0]-major(z0)[0]-x*first)/x**2<R("3.66")


def linear(v):
    for i in range(160):
        s=R(2*i+1,1)/16
        e2=(g2*s).exp()
        e4=(g4*s).exp()
        d=v.copy()
        d[:2]*=e2
        d[2:4]=e4*v[2:4]+sq2*v[4]*(1/e4-e4)*u0[2:]
        d[4]=v[4]/e4
        d[5]=z0
        Z=lifts(d)[:L,psi]
        assert wnorm(Z)<3000
        f=projection@(Z@Z.T).ravel()*t
        f[basis]+=d[:4]
        f[i2.index((1,0,1))]+=d[0]
        f[i2.index((0,0,2))]+=d[3]
        # The constant linear orbit from charge restoration.
        ed=2*t*abs(v[5])*(nq@nq).sqrt()*R(".44").exp()*3000
        h=hessian@f
        assert h[1,1]-4*ed>R(".01"),(i,h[1,1])
        assert all(h[0]+4*ed<0) and h[2,2]-4*ed>0
        for k in (0,1):
            nn=jx[:,k].astype(object)**2
            assert 8*f[basis[2+k]]-abs(f)@(nn*(nn-1))/3-4*ed>0



# Strict outward test oracles. Each is checked against the newly computed balls.
def report(v,stream):
    records={}
    def bound(name,value,lo,hi):
        assert R(lo)<value<R(hi),(name,value)
        records[name]=[lo,hi]

    noise=R("1e-14")/t
    spread=R(0,16*noise)
    def read(f,x):
        row=region(f,x,z0)
        return (hessian[1,1]@row+spread,(wt@(row*row)).sqrt()+R(0,noise))

    samples={}
    slabs=0
    for j,C in enumerate(stream):
        f=density(C)
        geometry(f,j)
        if not j:
            samples[0]=read(f,-one)
            bound("initial_rms_scaled",samples[0][1],"1.00012","1.00013")
        slabs+=1
    assert slabs==5
    for time in (18,19,20):
        samples[time]=read(f,R(time-18)/2)
    lo=R("18.16")
    hi=R("18.18")
    left=read(f,(lo-18)/2)
    right=read(f,(hi-18)/2)
    bound("H_left",left[0],".000012",".000019")
    bound("H_right",right[0],"-.000014","-.000008")
    bound("rms_left",left[1],"1.3089","1.3090")
    bound("rms_right",right[1],"1.3092","1.3094")
    bound("H_end",samples[20][0],"-.00224","-.00222")
    # Readout on the whole event box. No intervention on the evolving state.
    m=(hi+lo-36)/4
    rad=(hi-lo)/4
    h=hessian[1,1]
    for shell,low,high in [(6,"-.023","-.020"),(8,".006",".008")]:
        mask=(ix**2).sum(1)==shell
        Hlin=2*((C[:,:L,psi]@q)[:,mask]@h[:L][mask])/t
        bound("linear_readout_"+str(shell),region(Hlin,m,rad)+spread,low,high)
        full=(jx**2).sum(1)==shell
        Htotal=f[:,full]@h[full]
        if shell==6:
            bound("density_6",region(Htotal,m,rad)+spread,".043",".044")
        if shell==8:
            bound("density_8",region(Htotal,m,rad)+spread,"-.043","-.041")
    return records,samples


def main():
    import geo009_independent as ind
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--write-run",action="store_true")
    args.add_argument("--lean-cache",type=Path)
    opt=args.parse_args()
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    constants()
    v=initial()
    linear(v)
    records,samples=report(v,paths(v))
    audit=ind.trajectory(P,parent,B,W,V,v,t,mu,beta)
    assert set(audit)==set(samples)
    near={}
    for tau,pair in samples.items():
        for check,number in zip(pair,audit[tau]):
            assert abs(check-R(number))<R(".00001")
        near[str(tau)]=[round(z,7) for z in audit[tau]]
    result=dict(id="R-600",contract_sha256=PIN,verifier=digest(Path(__file__)),
                independent=digest(Path(ind.__file__)),open_bounds=records,
                independent_H_and_RMS_over_t=near,
                trajectory={"step_count":5,"substeps_per_step":64,"degree":22,
                            "state_error_max":"1e-14","defect_max":"1e-16",
                            "transition_tau_open":["18.16","18.18"]},
                meaning="First pair on one restored trajectory. See proof for error budgets.")
    if opt.lean_cache:
        harness.SOURCE=ROOT/"verification/lean/Tect/GeometryCrossing.lean"
        kernel=harness.run(opt.lean_cache.resolve(),Path.home()/".elan")
        result["partial_lean"]={k:kernel[k] for k in ("compiler_version","toolchain",
            "source_sha256","package_revisions","declarations","exit_code")}
    if opt.write_run:
        if not opt.lean_cache:
            args.error("Issuance requires Lean")
        with RUN.open("x",encoding="utf-8",newline="\n") as gfile:
            gfile.write(json.dumps(result,indent=2)+"\n")
    else:
        issued=json.loads(RUN.read_text())
        if not opt.lean_cache:
            issued.pop("partial_lean")
        assert result==issued
    print("GEO009: PASS (five slabs, 320 time boxes, same-data control and FFT replay)")


if __name__=="__main__":
    main()

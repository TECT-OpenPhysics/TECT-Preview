# EXCH-018: joint variation on comparable radii (partial checkpoint)

## Locked question and conclusion

Use R-585, R-586 and R-587, including the same two full vector paths
(or same-cutoff flows), positive floors, rectangular K,2K projections,
normalized pairing, side-16 periodic three-torus, canonical time and
fixed Taylor base. The scalar mixed diagnostic is not the full Hessian.
For $m=j+k$, $a=|j|^2\le b=|k|^2$, $c=|m|^2$, $R=1+c$, write
$P(u)=u^2-\gamma u$, $E=P(a)+P(b)-P(c)$ with the original shift.
Keep $a>R^{3/4}$ and $|E|<R^{5/12}$, and exchange for the other order.
For every **fixed** $\delta>0$, on the part $a\ge\delta R$ we obtain
\[
 |V_{\delta}|\le C_{B,\delta}|I|\,\sup_I d_0^2,
 \qquad d_0=\|\Psi^+-\Psi^-\|_2+\|\chi^+-\chi^-\|_2 .
\]
The estimate survives arbitrary fixed deletions in this part. It needs
no additional regularity or individual frequency law. The constant is
not proved uniform as $\delta$ tends to zero. The requested estimate on
the entire mask is **HOLD_FOR_EVIDENCE**.

Indeed on finite sums use the *common* product
$P_r=Z_m(r)\overline{W_j(r) W_k(r)}$ of the R-587 kinetic profiles.
The exact integral after integrating the full derivative by parts is
\[
 V=\sum M\int_s^t e^{i\lambda E r}(P_r-P_s)\,dr,\quad
 M=AF(A^2)(a+b)+A^3F'(A^2)(c-j\cdot k).
\]
Both endpoints in this identity matter. The high rotation rates in
the three separated slots do not multiply the product on the right.
In particular a single triple of the translated R-587 preparation
costs at most $O(|I| S^{-4})$, not its separated derivative size.
The issue is simultaneous summation, not a single rotation.

Use dyadic $C\le c<2C$. Then $a,b,c\asymp_\delta C$ for large $C$.
We prove below that each of the three pair graphs in R-586 section 2
has no complete $u$ by $u$ rectangle for some **constant** $u(\delta)$
on this block, even using the whole phase tolerance $D=O(C^{5/12})$.
Use the bounded-degree graph with this enlarged tolerance, the order,
the block, and both lower bounds on $a$, not a test of membership in
a third amplitude support. By Tidor and Yu, arXiv:2407.20221v3,
Theorem 5.2 p.16 (same three-dimensional hypotheses as R-586), each
pair count on finite sets of sizes $l,h$ is
$O_\delta((lh)^{3/4}+l+h)$. Thus R-586 section 5's decreasing-rank
summation applies with constant $u$, **without** dyadic modulation
summation. Explicitly on blocks of sizes $2^i\le 2^j\le 2^k$ apply
the smallest-pair bound and divide by $2^{(i+j+k)/2}$; this costs
$O_\delta(2^{-(k-j)/2}(2^{-(j-i)/4}+2^{-i/2}))$.
The block suprema multiplied by square roots of block sizes have
controlled square sums by the preceding blocks. Use Cauchy at fixed
gaps and sum the geometric kernels. Put $|M|\lesssim_A 1+c$ on $Z$.
Sum in $C$ by bounded overlap on $m,k$ and Cauchy, retaining the
global norm on $j$. This bounds $P_r$ and $P_s$ separately after
recombination. Absolute convergence on the right follows. R-587
justifies passage on joint subsequences on the derivative side.

## From a large rectangle to a limiting configuration

Suppose otherwise along blocks tending to infinity with both sizes
unbounded. Call the vectors of the two roles $x,y$ initially unscaled;
their missing vector is $x+y$. For two inputs use $\epsilon=1$.
For input and output, negate the input, use it as $x$, put the output
in $y$, and use $\epsilon=-1$. In both cases
\[
 |\epsilon P(|x|^2)+P(|y|^2)-P(|x+y|^2)|\lesssim D.
\]
Take the smaller input as $x$ in the two-input case.
All three squared lengths are comparable to $C$.

Neither side has four collinear points at sufficiently large scale.
Use a unit line direction, origin at one point and distances separated
by at least one. At fixed output, the sum of the two input polynomials
has second derivative $\gtrsim C$ on the line since the sum of squared
distances is at least half the output square. This contradicts the
second divided difference bound $O(D)$. Otherwise the polynomial is
a difference of shifted quartics plus a constant, up to sign. If $v$
is the fixed input, $u$ the line origin and $h$ the direction, its
cubic coefficient is $4h\cdot v$ up to sign, hence $h\cdot v=O(D)$
by third differences. The quadratic coefficient up to sign is
$2(|u+v|^2-|u|^2)+8(u\cdot h)(h\cdot v)+4(h\cdot v)^2$.
The first difference of squares has size comparable to $C$ by the
phase and the fixed input square, whereas all the other terms and
the cubic contribution to any second difference are $O(D\sqrt C)=o(C)$.
Reversing $v$ gives the same test. Consequently four equal radii
on one side are impossible: for each opposite point the missing
integer square is unique by spacing of $P$, so the opposite points
are all orthogonal to two independent differences.

Discard duplicates of the squared radii on each side. We may take
a fixed large number (say 12) of points per side so that, after
division by $\sqrt C$, all points on a side tend to a common vector,
and all pairwise squared-radius gaps on each side are respectively
$C^{-\alpha+o(1)}, C^{-\beta+o(1)}$, $0\le\alpha,\beta\le1$.
Also on each side the ratios of spatial distance to absolute
squared-radius gap have a common limit, possibly infinite.
To see this use finite covers for the positions and finite Ramsey
on pairs, coloring by the gap's negative logarithm to base $C$
and by the ratio compactified by arctangent. Use successively finer
finite meshes along a diagonal sequence, then compactness.
For each finite coloring the extraction only needs pigeonholing:
pick a vertex and keep a largest class of remaining vertices with
one color to it. Repeat enough times to pick 12 of the selected
vertices with the same outgoing color. The initial sizes may be
arbitrarily large.
All these choices are inside a complete rectangle.

Take interior base points $x_*,y_*$ in radius order, and now normalize
all vectors by $\sqrt N$, $N=|x_*+y_*|^2\asymp C$ in original units.
Below $m=x_*+y_*$ is unit in these coordinates. Use parameters
$s=|x+y_*|^2$, $t=|x_*+y|^2$ with both base values 1, and gaps of
orders $w=N^{-\alpha+o(1)}, z=N^{-\beta+o(1)}$, respectively.
Here and below this notation for a bound on all gaps means the
largest and smallest can differ by a subpower; powers with a strict
margin absorb those factors. In fact one can use actual gaps in all
limits without a strict power margin. For $r=|x_*|^2,q=|y_*|^2$,
$P_N(v)=v^2-\gamma v/N$, and $\eta=N^{-19/12}$, we have
\[
 |x|^2=r_N(s)+O(\eta),\quad |y|^2=q_N(t)+O(\eta),\quad
 2x\cdot y=B_N(s,t)-r_N(s)-q_N(t)+O(\eta).
\]
The smooth positive branches satisfy
$P_N(r_N)=P_N(r)+\epsilon(P_N(s)-P_N(1))$ and similarly
for $q_N$ with sign plus;
$P_N(B_N)=P_N(s)+P_N(t)-P_N(1)$.
All derivatives of any fixed order stay bounded by comparability.
These formulae follow by subtraction from the base row and column;
the error is smaller than a single integer-square step $1/N$.
Hence the parameters really have the stated gaps, and the common
velocity limits persist since the changes of parameter have derivatives
tending to nonzero constants. The limiting $B$ is $\sqrt{s^2+t^2-1}$.
In the following use $r,q$ also for their positive limits;
$\epsilon r^2+q^2=1$, $r\le q$.

A rectangular difference of the dot matrix is a multiple of $1/N$.
Its smooth part is $O(wz)$; if $\alpha+\beta>1$ all vanish.
The two affine difference spans would be orthogonal, impossible
since both have dimension at least two. Thus $\alpha+\beta\le1$.

## Discrete first and second derivatives

Use first secants $X_i=(x_i-x_*)/d_i$ where $d_i=s_i-1$,
and $Y_j$ with $e_j=t_j-1$. Use one positive and one negative
increment per side. Put
\[
 U=2(X_+-X_-)/(d_+-d_-),\quad
 l_i=d_i|X_i|^2,\quad u=(l_+-l_-)/(d_+-d_-),
\]
with $V,k_j,v$ the corresponding second difference, scalar
and weighted mean for $Y$ (here $V$ locally denotes a vector).
Thus $u$ is a convex average of the squared speeds, and
$|l_i|/u\le d_+-d_-$. Use corrected first vectors
$X=X_i-l_i U/(2u)$ and $Y=Y_j-k_j V/(2v)$, independent of which
secant is used. They are convex averages. We have exactly
$m\cdot X=m\cdot Y=1/2$, $m\cdot U=-u$, $m\cdot V=-v$.
Write $x_*=p m+h$, $y_*=(1-p)m-h$, $k=|h|^2$;
$p=(1+r-q)/2$, $k=r-p^2>0$ in the limit (strict triangle
inequalities, or the rational parametrization below).
Set
\[
 L=\epsilon/r,\ M=1/q,\ R_2=L-\epsilon L^3,\ S_2=M-M^3,\quad
 A=(L-p)/(2k),\quad B=(1-p-M)/(2k),
\]
\[
 P_u=(R_2/2-(1-p)u)/k,\qquad Q_v=(p v-S_2/2)/k.
\]
These symbols are local to the geometric argument.
In the plane of $m,h$ the projections of $X,Y,U,V$ are respectively
\[
 m/2+Ah,\quad m/2+Bh,\quad -u m+P_u h,\quad -v m+Q_v h
\]
up to errors $o(1),o(1),o(1+u),o(1+v)$.
For instance $2x_*\cdot X_i=(r_N(1+d_i)-r)/d_i-l_i+O(\eta/|d_i|)$.
The second difference error $O(\eta/w^2)$ is $o(1+u)$:
lattice spacing gives $u\gtrsim N^{-1}/w^2$ using the maximum
gap. For the first vector the correction removes the $l_i$ term;
the remaining smooth errors vanish by the convex weights.
The same reasoning applies on the other side.

The four mixed products have limiting targets
\[
 X\cdot Y=-1/2,\quad U\cdot Y=X\cdot V=1,\quad U\cdot V=-d,
\]
with errors respectively $o(1),o(1+u),o(1+v),o((1+u)(1+v))$.
If $\alpha+\beta\le2/3$ use $d=5$: the mixed differences up
through orders $(2,2)$ converge since $\eta/(wz)^2=o(1)$.
The factor 2 for a second divided difference is essential.
Otherwise every two-by-two minor of the rectangular differences
based at the corner vanishes. Indeed its size in integer units is
\[
 O(N^2((wz)^3+\eta wz+\eta^2))=o(1)
\]
by smooth divided differences and the strict exponent. Hence the
mixed products have rank one. First secant products still converge
since $\eta/(wz)\to0$. A further row difference has error
$O(\eta/(w^2z))=o(1+u)$: divide the $N^{-7/12+o(1)}$ first error by
$w(1+u)\gtrsim N^{-1/2}$ up to subpowers. Similarly for columns.
The last target then follows with $d=2$ by the rank-one identity,
not by differentiating the noise twice more.

Subtracting the planar dot products leaves a matrix of rank at most
one (the common normal direction). Put
\[
 H=-3/4-kAB,\quad J(u)=1+u/2-kP_u B,\quad
 K(v)=1+v/2-kQ_v A,\quad Z_d(u,v)=-d-uv-kP_uQ_v.
\]
Consequently
\[
 H Z_d-J K=o((1+u)(1+v)).
\]
Both speed limits are finite. Indeed if both diverged, divide the
two original secants by their lengths. Each unit direction approaches
the normal line: $|l_i|/|X_i|=|x_i-x_*|\to0$, and similarly
for the others. This contradicts bounded mixed first products.
If just the first diverges, both opposite secants have normal
component tending to zero, so $v\to v_0=1/4+kB^2$. But the
coefficient of $u$ in $HZ_d(u,v_0)-J(u)K(v_0)$ is nonzero
(see exact checks below). The other case uses $u_0=1/4+kA^2$.

The second vectors are bounded too. If the normal component of
$U$ diverged, both opposite first secants and $V$ would have
vanishing normal components by the mixed bounds. This forces
$H=K(v_0)=0$, excluded below. Similarly $H=J(u_0)=0$ is excluded.
These arguments work for any opposite-sign triple, and one may
rebase at the middle of any selected triple: changing the opposite
base is a smooth change of parameter with the same limiting first
derivative, up to $O(\eta)$ errors in the values.
Thus every triangle area is $O(w^3)$ or $O(z^3)$ by the exact
second-difference formula. Some triangle per side has nonzero area,
at least $1/(2N)$ by the integer cross product. We conclude
$\alpha,\beta\le1/3$. In particular $d=5$.

## Planarity and the third difference

If $\alpha+\beta\le1/2$, take four nodes per side. Replace rows
and columns of twice the dot matrix by divided differences of orders
0 to 3 multiplied by the respective factorials. Errors through
$(3,3)$ vanish since $\eta/(w z)^3=o(1)$. The limiting matrix is
\[
 \begin{pmatrix}
 1-r-q&1-M&-S_2&-S_3\\
 1-L&-1&2&-6\\
 -R_2&2&-10&54\\
 -R_3&-6&54&-450
 \end{pmatrix},
 \qquad R_3=-3\epsilon L^2R_2,\quad S_3=-3M^2 S_2.
\]
Its determinant is nonzero by the check below, impossible for a
dot matrix in three dimensions. Thus $\alpha+\beta>1/2$.
Now every mixed three-by-three minor in integer units is
\[
 O(N^3((wz)^6+\eta(wz)^3+\eta^2 wz+\eta^3))=o(1).
\]
Here a smooth mixed minor of size $i$ costs $(wz)^{i(i+1)/2}$
by divided differences including the base nodes. Expand by error
rows and columns. Thus at least one side is planar: if each
difference span were three-dimensional their dot matrix would
have rank three.

For a planar first side, the first and second difference vectors
span its direction plane with uniformly bounded inverse on their
span, by the nonsingular mixed two-by-two limit with $d=5$.
Let $T$ be six times the third divided difference on four nodes
including our three. Its products with $y_*$ and an opposite
first secant have limits $-R_3/2$ and $-3$; the error is at most
$O(\eta/(w^3z))=o(1)$ plus vanishing smooth errors.
The two functionals on $X,U$ have limiting determinant
$(2-3L+\epsilon L^3)/4\ne0$. Therefore
\[
 T=\pi X+\sigma U+o(1),\qquad
 \pi=\frac{-6L(1-\epsilon L^2)^2}{2-3L+\epsilon L^3},
 \qquad \sigma=\pi/2-3.
\]
If $3\alpha+2\beta<19/12$, we could also take the mixed
$(3,2)$ difference: $T\cdot V\to27=\pi-5\sigma$ would give
$\pi=-8$. For the positive sign $L>1$ gives
$\pi=-6L(L+1)^2/(L+2)<-8$; for the negative sign $\pi>0$.
The same argument holds for a planar second side with $M$ in
place of $L$ and positive sign; $M>0$, $M\ne1$, and the formula
equals $-8$ only at 1. Thus if only the second side is known
planar, $2\alpha+3\beta\ge19/12$, whence $\alpha\ge7/24$.

In that last case the first side must also be planar. The products of
$T$ with $Y,V$ are bounded by $O(1+\eta/(w^3z^2))$. Its products
with $y_*$ and the endpoint average $m+O(w)$ are bounded: the first
as above and the second
by taking a third divided difference of $|x+y_*|^2=s$.
In detail the divided-difference product rule leaves products of
first and second differences, already bounded, plus the third
difference dotted with the sum of the two endpoint vectors
$x+y_*$. This replaces $m$ by a vector tending to $m$ in the
linear system. At least one of $Y,V$ has a normal component
bounded away from zero along a subsequence, since otherwise
$H=K(v_0)=0$. Hence $|T|=O(1+\eta/(w^3z^2))$.
In particular $w|T|=O(w+\eta/(w^2z^2))=o(1)$.
The volume determinant on four such points in integer coordinates
is bounded by
\[
 O(N^{3/2}w^6(1+\eta/(w^3z^2)))=o(1)
\]
since $\alpha\ge7/24,\ \beta\le1/3$. This follows from Newton
differences and the four-node Vandermonde. It vanishes for every
choice of the fourth point, using a fixed opposite triple and any
fixed interior triple of the first side. This proves first-side
planarity in all cases.

## Last compatibility test

Pass to limits at the middle base. Write $u=u_0+\xi^2$,
$v=v_0+\upsilon^2$, with $\xi,\upsilon$ the first normal components:
bounded second differences make the first secant limits agree.
Write $\xi_2,\upsilon_2$ for the second normal components.
The identities to be tested are
\[
 \xi\upsilon=H,\qquad \xi_2\upsilon=J(u),\qquad
 \xi\upsilon_2=K(v),\qquad \xi_2\upsilon_2=Z_5(u,v).
\]
The second divided differences on these four nodes have the same
limit: their differences are node gaps times the bounded third
divided difference. The third difference of the planar first side
satisfies $m\cdot T=-3X\cdot U$ in the limit by the same product
rule, hence
\[
 \xi\xi_2=D(u)=(\sigma u-\pi/2)/3+u/2-kP_u A.
\]
This last relation is essential; second differences alone do not
ensure incompatibility.

For reproducibility, the following finite polynomial checks use
$r=2z/(1+\epsilon z^2), q=(1-\epsilon z^2)/(1+\epsilon z^2)$.
Here $z$ is a new variable, not a gap. If $\epsilon=1$,
$0<z\le\sqrt2-1<1/2$ by ordering. Otherwise $0<z<1$.
The verifier uses the larger open intervals $(0,1/2)$ and $(0,1)$.
All functions before substituting $v=v_0+H^2/t$ are regular there.
The tests are zero-root counts for the two speed coefficients
and the four-by-four determinant, and polynomial coprimality with
the numerator of $H$ for $J(u_0), K(v_0)$.
For $H\ne0$ substitute $t=\xi^2$, $u=u_0+t$, $v=v_0+H^2/t$.
Both
\[
 HD(u)-tJ(u),\qquad t(HZ_5(u,v)-J(u)K(v))
\]
must vanish. Their numerator resultant in $t$ has no roots on
the indicated open interval after removing endpoint factors and
factors shared with the numerator of $H$.
If $H=0$ and $\xi=0$ then $D(u_0)=0$, excluded by coprimality.
Otherwise $\upsilon=0$, so $J(u)=0$ and
$t Z_5(u,v_0)-D(u)K(v_0)=0$. The corresponding resultant is
coprime to the numerator of $H$. This exhausts the cases.

These exact tests contradict rectangles of unbounded size, which
proves the comparable-radii estimate. Verification:
python -B -X utf8 verification/scripts/exch018_joint.py
(the proof, not the script, supplies the limiting argument).

## Boundary and adversarial checks

* No continuous interpolation curve of lattice points was assumed.
  Ratios of gaps need not be bounded. All power uses with subpower
  losses have slack, including the noise in the $(3,3)$ test.
* The dots are from the original Euclidean lattice, not arbitrary
  integer shell variables. Omitting integrality, the common normal
  or the ordering in the last root test would change the proof.
* This argument does not supply uniform constants for $a/c\to0$.
  For instance the line proof used a difference of squares comparable
  to $C$. With the low input fixed this can be only of size
  $a^2/C$. A bound on a single high line cannot be summed over all
  directions without another estimate. A failure of a sufficient
  incidence test would not refute the actual time-integrated bound.
* More precisely, on any dyadic output block, if $k$ ranges on
  only $J$ lines, fixing $m$ leaves at most $2J$ admissible pairs
  for large $C$: along each line the fixed-output phase has second
  derivative bounded below by a constant times $C$, as above.
  Cauchy first on these pairs and then on $m$ gives spatial cost
  $O(\sqrt J)$ since each $(j,k)$ has a unique output. One can
  also restrict $m$ to $J$ lines instead, fixing $k$; now the
  cubic argument above uses the fixed high input, so at most
  $3J$ pairs remain. The bounded-overlap argument still works.
  Thus a bounded number of high lines per block cannot by itself
  refute the full bound, even when $a/c$ tends to zero.
* The residual question is the same signed $V$ on
  $R^{3/4}<a<\delta R$ for one fixed $\delta>0$, all original
  modulations retained. A divergent sequence for the full estimate
  would have to escape every fixed comparable region. No claim about
  uniqueness, other Hessian terms, physical identifications or T-054.

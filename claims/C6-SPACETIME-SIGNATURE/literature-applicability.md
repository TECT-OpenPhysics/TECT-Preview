# C6-SPACETIME-SIGNATURE literature applicability

**Claim:** `C6-SPACETIME-SIGNATURE`
**Reviewed:** 2026-08-14
**Overall disposition:** `DOES-NOT-APPLY` for the present BCC-premised route; non-BCC alternatives remain `NOT-YET-ASSESSED`.
**Load-bearing use:** No.
**Authority rule:** `status.json` is the live claim authority and already removes B3 as a dependency. The older `claim.md` prose still names B3 and is treated as compatibility history, not current topology.

## 1 Exact target and intended role

The target is a theorem deriving three spatial dimensions, one temporal dimension, and Lorentzian signature `(-,+,+,+)` from a valid current TECT state and its low-energy fluctuation action. A usable import must derive rather than assume the dimension and sign, identify the time variable, prove the hyperbolic kinetic structure and common cone, and crosswalk the structural state and limits to the current owner.

## 2 Stable source locator

- Live claim state: `claims/C6-SPACETIME-SIGNATURE/status.json`, SHA-256 `a0d6d7cd99770cd97050eb28fc4dc69180191ba930de629ee023cffc3a2aa811`.
- Retired structural premise: `claims/B3-BCC-STRUCT/status.json`, SHA-256 `c0a651785ec4799540768b796173d8c41dc66b1d3aa8374fd556370e2ca00035`.
- Current failure authority: `negative-results/registry.md#r-2026-06-23-b3-bcc-structural-selection`, registry SHA-256 `546bbd65ee917eae68a9b1a3564431d3fcea72804d4aea79e061e002e097de0e`.
- Selected legacy anisotropy source: `archive/legacy/references/Docs/math/TECT-Math_IR_Bound-v4-thm-v4-2-final-formalization.tex.txt`, especially lines 120-156, source `LEG-SRC-132F4237530C54C6`, SHA-256 `c088cce3026ea41db752eee7c05eb5c8494bbb92837cc61e5d7f93361b3df525`.
- Reviewed geometry record: `archive/legacy/registry/records/LEG-T055-TRUNCATED-OCTAHEDRON-BZ-001.json`, SHA-256 `4b231155a293dc644f9b448326e33be3f5027998513e398b989a71952241755d`.

The selected source concerns anisotropy in a three-dimensional BCC/Brillouin-zone setup. It does not derive why space is three-dimensional or why one direction is temporal.

The bounded selected-index search was run on 2026-08-14 with
`python verification/scripts/legacy_search.py query --text "Lorentzian signature 3+1 spacetime" --claim C6-SPACETIME-SIGNATURE --limit 50 --json`.
It returned 50 rows spanning 22 unique source IDs. The limit was saturated, so the result is a reproducible search window rather than a total-corpus count; the selected source and reviewed record above control this disposition.

## 3 Assumption-to-model crosswalk

| Source hypothesis | TECT object or authority | Disposition | Load-bearing for target | Reason |
|---|---|---|---|---|
| A physical BCC vacuum supplies the background | `B3-BCC-STRUCT` | `FAILED` | yes | B3 is T0 `REFUTED`/retired and cannot be imported as a positive premise. |
| The source conclusion equals the 3+1 Lorentzian target | Selected anisotropy source | `FAILED` | yes | A conditional spatial anisotropy coefficient is not a dimensionality/signature theorem. |
| Three spatial dimensions are derived rather than assumed | `S^2`/three-dimensional Brillouin-zone integral | `FAILED` | yes | The integration domain assumes dimension three. |
| A temporal degree and relational-to-Lorentzian map are defined | No selected source | `UNASSESSED` | yes | No physical time variable or clock construction is imported. |
| The kinetic form is hyperbolic, ghost-free and has one negative signature direction | No selected source | `UNASSESSED` | yes | Positivity or suppression of spatial anisotropy does not fix Lorentzian signature. |
| The legacy field/action maps to the current A1/Reading-H/P1 owner | Current interface authorities | `FAILED` | yes | The required realization and full-energy maps remain open. |
| The source's suppression hypothesis holds | Legacy `H-SUPPRESSION` route | `CONDITIONAL` | no | Even satisfying it would not derive the C6 target. |
| Finite-volume, regulator, continuum and low-energy limits are controlled in one order | No current authority | `UNASSESSED` | yes | No such passage is registered for C6. |

## 4 Exact imported conclusion and scope

No physical conclusion is imported. The selected material may be reused at T0 for Brillouin-zone geometry, cubic-harmonic decomposition, or interval-integration methods after a separate applicability check. It supplies no quantifier over valid physical states, no emergent time, no Lorentzian sign, no common cone, and no current-owner limit theorem.

## 5 Reproduction and independent-check disposition

The reviewed legacy geometry record remains at a T0 ceiling with revalidation incomplete for the C6 target. The C6 card has `PACKAGE-PENDING` reproduction. No waiver is granted, and no numerical anisotropy PASS is accepted as proof of dimension or signature.

## 6 Adversarial checks

- **Convention/sign - UPHELD objection.** A positive or suppressed spatial anisotropy coefficient does not determine the Lorentzian kinetic sign.
- **Domain/regularity - UPHELD objection.** A three-dimensional Brillouin-zone integral assumes, rather than derives, the number of spatial dimensions.
- **Structural premise - UPHELD objection.** The BCC physical-vacuum premise is refuted/retired.
- **Limit/order-of-limits - UPHELD objection.** No temporal, low-energy, thermodynamic, continuum, or regulator passage is supplied.

## 7 Residual proposition or stop decision

Stop the present BCC-premised inheritance route. A successor must first provide a valid physical structural owner or an explicitly non-BCC alternative, then derive the low-energy mode content, one time direction, hyperbolic signature, ghost control, and a protected common cone with controlled limits. Non-BCC routes remain `NOT-YET-ASSESSED` rather than universally excluded.

## 8 No-overclaim boundary

This record does not change the C6 T1/ACTIVE scaffold. It does not prove or universally refute emergent spacetime, close `C6-BCC-PREMISE-BLOCKED`, restore B3, or advance Round-1, physical Sector A, or Pre-A.

## 9 PAH-OMC-019 scoped analytic addendum (2026-09-07)

This addendum is load-bearing only for the auxiliary R-512 form-closure
statement, not for the C6 signature target or the failed BCC inheritance.
The overall physical disposition above is unchanged.

Source: G. Teschl, Mathematical Methods in Quantum Mechanics, second edition,
author-hosted PDF, section 2.3, printed pp. 77-81, equations (2.47)-(2.49),
Theorem 2.13; consulted 2026-09-07:
https://www.mat.univie.ac.at/~gerald/ftp/book-schroe/schroe2.pdf .
The imported standard construction concerns a dense nonnegative symmetric
operator's form. Theorem 2.14 is not used to assume the desired closedness.

Crosswalk: R-511 gives dense D, symmetry, nonnegative E and S=-A:D->H with
||Ag||<=2 D_g M_g. The quotient check is supplied in the new certificate.
All are SATISFIED conditional on the pinned R-510/R-511 analytic inputs.
Self-adjointness, S(D) subset D and a global operator bound are not required;
the reference's quantum-time interpretation DOES-NOT-APPLY. Independent
direct epsilon and completion arguments, nine abstract Lean declarations
and non-importing/hostile exact checks support this scope; no signed
external review or formalized model measure theorem is claimed.

Objections: positivity alone suffices (UPHELD against that shortcut; exact
point-evaluation control); H-null diagonal pairing vanishes (UPHELD unless
energy-Cauchy, fixed-test proof used); complete-kernel or maximal-domain
identification (UPHELD, not asserted). The residual proposition is original
finite-semigroup selection/convergence in the fixed ordered comparison,
not further finite root tables. The method is standard reuse, while the
pinned PAH applicability and whole radial-subspace retention are the
programme-specific result. See the hash-pinned PAH-OMC-019 certificate and
result card for complete scope and the next separately activated contract.

## 11 PAH-v2 SG-001 fixed-time source crosswalk (2026-09-14)

Target: the exact original-time, original fine-Gibbs semigroup all-tail
compact-time convergence statement in PAH-v2-SG-001-prereg-v1.json, for the
unchanged R-573 fixed character. Source and definition hashes are in the
preregistration and PAH-v2-SG-001-result-v1.json. R-570's finite row generator
and symmetry domain, R-571's original CRT pullback, and R-573 sections 2-4
character/rate/prime lemmas are APPLIES at this exact tuple: every source
functional, regulator, full counting normalization, original time and map
hypothesis is SATISFIED. R-573 did not itself settle semigroup convergence.

The bounded literature search was finite Markov Q-matrix exponentials,
uniformization and finite variation of constants. Norris, Markov Chains,
chapter 2 section 2.1, DOI 10.1017/CBO9780511810633.004, is background only;
no inaccessible statement or infinite-dimensional limit theorem is imported.
The complete finite Poisson expansion and vector integral identity are
derived in the synthesis, followed by an independent forced maximum-principle
argument. No new common Hilbert space or Gibbs projectivity is assumed.

New residual proposition: the all-state error <=256/K propagates to a
uniform original-time error <=256*t/K. Exponential separation at fixed
t=1/10 and the exact arbitrary-prime-tail argument yield norm >=1/5 under
the original fine weights. The reproduction command replays both R-573
and the four SG-001 verifiers. Sign/half factors, retained evolved roots,
both fine/coarse errors, unchanged domain and all-tail quantifiers are
challenged in synthesis section 5. Five Lean bridges are partial; independent
implementation is not external-person review. No novelty or physical claim.

## 10 PAH-v2 GD-002 source-specific negative addendum (2026-09-13)

Target: the full-cylinder original fine-Gibbs L2 generator all-tail Cauchy
statement in PAH-v2-GD-002-prereg-v1.json. This is a separate operator-approved
diagnostic and does not replace the inherited sup algebra or R-572.
Source pins and exact field locators are in the preregistration/result card.
R-570 finite root/generator conventions and R-571 full-state CRT pullbacks
are SATISFIED at the fixed admitted square scope only. The displayed PAH-v1
functional and PAH-v2-r2 full counting coordinates, all roots, normalization,
fixed parameters and unchanged time are rechecked directly. R-572 is only
a negative control, not a Gibbs-L2 premise.

Bounded external query: Kuwae Shioya convergence spectral structures varying
Hilbert spaces 2003 publisher; Chinese remainder theorem finite cyclic random
walk characters eigenvalues generator. Kuwae--Shioya, Communications in
Analysis and Geometry 11 (2003), 599-673, doi:10.4310/cag.2003.v11.n4.a1
was identified as background, but its PAH limiting-Hilbert hypotheses are
UNASSESSED and no convergence theorem is imported. Disposition for such an
import: NOT-YET-ASSESSED. No legacy, Q3LOCK or TECT-YM premise is used.

The actual residual proposition is derived directly: a fixed fifth-residue
plaquette character, the original-rate all-state error <=256/K, the elementary
Euclid construction of arbitrarily late nonresidue primes modulo five, and
the fine-Gibbs norm lower bound. The source-to-formula crosswalk is in
crt-gibbs-defect-260913-v1.0.tex.txt, sections 1-5. It requires no Dirichlet
prime-distribution theorem or imported common-core result.

Independent disposition: non-importing coordinate/rate reconstruction,
directed Arb diagnostics, alternative character diagonalization and exact
mutation controls. The five Lean statements are parameterized bridges only;
the concrete analytic/model/prime proof is not fully encoded. Same-task
authorship is disclosed; external review is invited. Sign/half/multiplicity,
full invariant domain/hidden labels and fixed-observable all-tail quantifiers
are explicitly challenged in section 6. The result is a scoped negative
for GD-002, not a physical promotion, alternate-domain no-go or semigroup
verdict; state consistency and nontriviality are recorded separately.

## 2026-11-12: PAH-STATE-001 / R-577 display-state sufficiency

Target: exact Markov sufficiency of the original displayed fields on one
admitted PAH-v2 finite square, including the original stationary Gibbs law.
Primary source: Tian and Kannan, Stochastic Analysis and Applications 24
(2006), 685-702, DOI 10.1080/07362990600632045, Definition 2.9 and Theorems
2.10-2.11 at p. 689; author-hosted PDF
https://people.nmsu.edu/jtian/publications/2006-3.pdf, accessed 2026-11-12.
Bounded search used finite CTMC strong lumpability and stationary reversible
projection terms. The relevant PDF page was inspected directly.

Finite space, fixed partition and homogeneous finite generator: SATISFIED.
Constant generator action on fibres: FAILED by the exact source witness.
Disposition: APPLIES to the standard criterion, whose necessary implication
is also derived directly. No external limit or physical theorem is imported.
Stationary Gibbs support and detailed balance are independently rechecked;
the stationary compression identity is proved in the synthesis. This is
standard theory, with a new model-specific counterexample, not world-first
lumpability mathematics. Older EXP-001362 spatial free-vertex restrictions
are reference-only, not the same projection. R-570 finite consistency and
R-575/R-576 cutoff freezing keep their original scopes.

Exact source hashes, unchanged functional/reference/normalization, finite
parameters and no-limit scope are in the preregistration and result card.
Independent and hostile in-session analytic/code checks accepted the note.
Sign/half/multiplicity, gauge/domain redundancy, stationary-versus-all-start
distinction, and limit nonuniformity were challenged explicitly. Four Lean
declarations cover only abstract algebra bridges. No external-person review
or physical carrier/clock/Pre-A/QFT/gravity claim is made.

## 2026-11-12: TECT-EXCH-001 / R-578

Primary internal source: R158 charge-ensemble manifest/decomposition and A1
production manifest, pinned in the EXCH001 contract. APPLIES-CONDITIONALLY
only to unchanged P1 on the same torus, pairing, floors and exact regulator.
The full parent, old minimizer and old coexistence multiplier do NOT match
and are not inherited. No PAH/GFT/Reading-H conclusion is imported.
The new reservoir, bracket and coefficients are explicit hypotheses.
Standard Hamiltonian continuation, square completion and finite-dimensional
compactness are supplied in the synthesis; no novelty priority is asserted.
Independent/hostile reviews checked signs, factors, projection, total-charge
multiplier and K-dependent jump; the threshold wording was corrected to an
infimum. Six Lean lemmas do not encode ODE/compactness. R158 primary35/35
and independent24/24 passed; its old full deterministic-PDF rebuild failed
under the current engine. Original PDFs and expected hashes were restored
unchanged. No full legacy verifier PASS or physical/limit promotion.

## 2026-11-12: fixed-sector EXCH002 / R579 and separate ALT001

Pinned R158 fixed-charge minimization APPLIES-CONDITIONALLY at Qstar only
to the pure-Psi boundary. Its arbitrary-amplitude plane/current identity,
not its minimizing theorem, evaluates the same-Q mixed trial below rho_star.
R578's complete finite-K conserved flow applies unchanged; only the fixed
charge sector is newly selected. All source/reference/time/regulator fields
are preserved in EXCH002's hash-pinned admission.

External primary source: Teschl, ODE and Dynamical Systems, author AMS
preliminary PDF, section9.2 Theorem9.4 printedp259/PDFp270 at
https://www.mat.univie.ac.at/~gerald/ftp/book-ode/ode.pdf.
SHA256362433156525216abf596c17ce843204510e96d57afa4284a37c7aa5a9ffc36e.
The root and hostile reviewer read the complete relevant page; it includes
center directions. APPLIES: finite-K C-infinity field, co-rotating fixed
point, positive transverse eigenvalue. Backward convergence and conservation
put its unstable manifold in the same Q sector. Hyperbolic-only theorems
are NOT imported. No infinite-dimensional/physical conclusion is inherited.
Compact-sector energy gaps prove minimum-set stability and no outside
full-state attraction directly. Standard methods, not originality claims.

Independent/hostile checks separated Hessian sign from actual BdG growth,
set from individual-orbit stability and full-state from coarse-observable
relaxation. Six Lean lemmas cover partial algebra only. ALT001 is a separate
same-condition structural comparison: no tensor stability superiority,
full P1 U3 symmetry or all-time response dominance is imported.

## 2026-11-12 -- EXCH003 physical state and observable crosswalk

Target: one calibrated physical preparation/law/instrument packet for unchanged
EXCH, not merely a shared cubic interaction. Internal EXCH001/002 hashes,
full P1 identity, dimension, Fourier domain, pairing, charge and tau are
preserved. R578 supplies phase symmetry/complete finite flow, R579 supplies
the unchanged single nonzero sector and its no-attraction boundary only.

Primary source manifest: `strategy/physical-candidates/TECT-EXCH-003-sources-v1.json`.
Syassen0704.2155v2 p1Eq1/p2Fig1/Eqs2-3: APPLIES as a genuine pair-conversion,
Mott preparation and absorption-imaged population template. FAILED as full
P1 identity; fixed-hold controls, losses and detector differ. Heinzen
cond-mat/0110565v1 p1Eqs1-2/p2Eqs3-4,7: APPLIES-CONDITIONALLY as an explicit
mean-field mechanism; factorization/rotating frame/drive/loss are named,
not imported as exact EXCH state or time. Root read/rendered complete first
two pages; source and hostile reviewers independently inspected locators.

Residual exact diagnostic: same full H/Q/populations and opposite invariant
pair current disprove universal phase-blind population closure for all full
Dirac preparations. Reference Fock matrix elements disprove unconditional
charged-first-mean factorization, not every classical representation. No
standalone quantum construction, new source owner, numerical phase sweep or
limit theorem is imported. Primary17/independent26 and five partial Lean
lemmas support the finite diagnostic, with separate hostile source audit.

Sign/factor/orthonormal-volume and full constant-energy checks PASS. Native
state, full-law error control, count/action/clock normalization, actual pair
instrument/covariance/backaction and unused intervention remain MISSING.
No observed oscillation is counted as an EXCH prediction. Physical result
HOLD_FOR_EVIDENCE; re-entry needs the single calibrated packet or precise
error. Bounded source search does not prove global absence or novelty.

## 2026-11-13 -- EXCH004 independent native pair-readout audit

Target: independently infer the current-relevant pair quadrature on one
prepared physical state and test an unused response with calibrated errors.
Exact versions/pins: `strategy/physical-candidates/TECT-EXCH-004-contract-v1.json`.
Donley0204436v2 PDFp1-5 APPLIES to actual preparation/recombination/detection,
but NOT to an independently calibrated pre-readout pair inverse map.
Goral/Kohler/Burnett0407627v2 PDFp2,5-6 Eqs2-12 APPLIES-CONDITIONALLY to
the multichannel functional. Its two-body return analogue and composite
pulse/continuum phase are NOT a calibrated many-body detection instrument.

Root hash-checked both PDFs and read/rendered complete relevant pages;
separate source/hostile reviewers independently checked exact locators.
P1/PAH/EXCH original state, regulator, reference, normalization and time
remain unchanged. No native carrier/P1 identity or limit is imported.
R580 supplies only the prior population-closure/state-correlation boundary.

Standard effect-row/nullspace algebra is reused as a conditional diagnostic,
not a new theorem or source-native two-level replacement. Fifteen primary
and fourteen independent checks retain fixed current-coupling phase,
admissible differences, full covariance and nonlinear survival normalization.
Physical state/effect calibration, nuisance/leakage bounds, joint errors
and a role-frozen unused outcome remain MISSING. The159us source case was
seen before role assignment and receives no blind/prospective validation.

Overall source-scoped HOLD, no physical no-go and no new R/negative ID.
Re-entry requires one changed-hash source-native analyzer-and-outcome packet
or exact source/math error; no extra analogy, model/damping/time repair,
fitted phase or automatic successor. Existing Lean sources unchanged;
an algebra proof cannot manufacture the missing measurement calibration.

## 2026-11-15: EXCH005 native-analyzer eligibility

Exact target: a phase-referenced native pair analyzer on the same pre-readout
preparation, before any numerical reconstruction. Yu arXiv2012.09043v1
(hash and page locators in the EXCH005 contract/assessment) is APPLIES as a
new heteronuclear preparation/conversion reference, NOT-YET-ASSESSED as a
complete independently calibrated instrument. He Science DOIaba7468 remains
NOT-YET-ASSESSED because the full primary article could not be retrieved;
an indexed abstract is discovery only. No unavailable article is rejected.

Convention guard: heteronuclear pair normalization cannot inherit identical-
boson sqrt(2) or EXCH current factors. Domain guard: actual preparation,
loss and all detection operations cannot be replaced by an ideal qubit.
Limit guard: source laboratory finite windows supply no EXCH time or limit.
No mathematical theorem is imported. Software tests cover hashes and
eligibility flags; source and hostile reviews are separate AI reviews.
The physical packet remains missing and no new R/negative ID is issued.

## 2026-11-15: EXCH006 augmented dynamical factorization

Exact target: one autonomous drift for (H,Q,Npsi,Nchi,ReZ,ImZ) on all full
original EXCH states at Qbar, each fixed finite K>=1. R580 APPLIES for the
current identity and original definitions, but explicitly does not supply
augmented closure. EXCH004 APPLIES only to conditional instrument inverse
algebra, not dynamical state sufficiency; EXCH005 remains parked.

Toth et al., SIAM J Appl Math57(6),1531-1556(1997), DOI10.1137/s0036139995293294,
author-hosted abstract at https://collaborate.princeton.edu/en/publications/the-effect-of-lumping-and-expanding-on-kinetic-differential-equat/
was read for exact-lumping terminology only. The full theorem is
NOT-YET-ASSESSED and not imported. Self-contained chain-rule necessity is
sufficient; no linear lumping or reaction-network assumptions are used.

SATISFIED crosswalk: exact manifest/backend bytes, proposed reference P1,
three components, side16 torus, exact Fourier K/2K and orthogonal projection,
positive floors, full energy reference, canonical tau/bracket and original
Qbar. Reproduction: two non-importing complex/real canonical formulations
and independent/hostile proof review. The existing Lean factorization lemma
is freshly recompiled, not claimed to formalize the full P1 witness.

Convention: V cancels between constant-amplitude bracket and H=Vh; norm
current is not energy. Domain: full first variations at constant initial
fields vanish for derivative terms; no invariant reduced subspace assumed.
Limit: every separately fixed K only, no limit theorem. Residual R581 is the
explicit same-full-readout/different-drift witness, not a general new lumping
theorem or physical conclusion. EXCH005 packet remains unfilled.

## 2026-11-15: ALT002 matched full linear dynamics

Target: classify all three source-eigenaligned rank-one order spectra and
full fixed-Q tangent linear flow at matched reservoir charge/energy. Pinned
P1 proposed reference/EXCH001/ALT001/R579 are SATISFIED for their exact fields,
coefficients, floors, cutoffs, bracket/time, fixed torus and Qbar only.
R579 scalar block APPLIES after rederiving the tensor full Hessian; initial
ALT001 cancellation/response does not imply stability. Full-P1 U3 symmetry
is FAILED as an import and never used; a real M eigenbasis is a coordinate
change, not a model symmetry. Exact rank-one charge match replaces the
invalid C=chi I shortcut.

Primary source consulted: Teschl official author's ODE PDF at
https://www.mat.univie.ac.at/~gerald/ftp/book-ode/ode.pdf, section3.1,
equations3.5-3.7 and nilpotent series, printedp60/63 (PDFp70/73).
Relevant complete pages inspected; reference-only matrix exponential.
All required block identities/solutions are derived directly, so no
nonlinear instability theorem or unassessed general Jordan theorem is imported.

Independent real Poisson/Hessian and tighter Sturm/pi/convex certificates
falsify sign/factor and finite-sampling errors; a monotone tail covers every
remaining lattice mode. Convention guard: r=sqrt(q), six orthonormal complex
tensor coordinates, pointwise Frobenius contraction. Domain guard: zero-mean
reservoir perturbation lies in an exact fixed-Q curve and survives GLOBAL
phase quotient; no undeclared local gauge. Limit guard: cutoff-independent
finite-time LINEAR bound is not full nonlinear/common-core/limit dynamics.
Residual R582 is source-specific native order classification plus universal
constant-reservoir shear. No physical selection or mainline promotion.

## EXCH-016 / R-586: three finite projections (2026-12-13)

**APPLIES, INHERITED.** For the free mixed H2 endpoint use Jonathan Tidor
and Hung-Hsun Hans Yu, [Multilevel polynomial partitioning and semialgebraic
hypergraphs](https://arxiv.org/pdf/2407.20221v3#page=16), Theorem 5.2,
printed p.16, arXiv:2407.20221v3. Independent reading checked the unequal
part sizes and dependence on the forbidden biclique size. We inherit the
published argument as an external mathematical input, not a kernel proof.
The only import is the edge bound O(sqrt(u) (mn)^(3/4) + u(m+n)) for
K_{u,u}-free bipartite semialgebraic graphs of bounded total degree on
two finite point sets of sizes m,n in R^3. No epsilon loss is allowed.

- SATISFIED: use two tagged finite sets of integer wavevectors in R^3;
  translate one set if disjoint point locations are required. For each
  ordered choice of the two roles the missing vector is affine.
- SATISFIED: polynomial inequalities describe a<=b, c in a dyadic
  shell, a^4>(1+c)^3 and |E|<=2D. No membership test for an arbitrary
  third amplitude support. Coefficients vary but total degree is bounded.
- SATISFIED by the local proof, not imported: exclusion for
  u=ceil(const D^(5/4)) on all three projections. The rank argument
  works on complete rectangles only. It would not follow from a row count.
- Internal inputs SATISFIED: EXCH-014/015 fix the same positive floors,
  coefficients, real normalized pairing, rectangular modes and side-16
  torus, fixed finite canonical time and scalar free variation. The
  EXCH-016 partial audit is historical, not a premise of this estimate.
  No legacy data, fitted dispersion, physical sector or state transfer.

Hostile checks: the kinetic shift survives completing the square;
the small missing radius is not assumed comparable to c; no infinite
volume or nonlinear evolution limit enters a finite graph estimate.
Residual work: prove the rectangle exclusion with nonuniform scales,
sum the weighted dyadic incidence bound, and then the time kernel.
Search scope: shifted-square restriction and sharp semialgebraic
Zarankiewicz estimates. No unshifted restriction estimate or novelty
claim is imported.

## EXCH-017 / R-587: actual interaction profiles (2026-12-13)

**APPLIES, INHERITED.** R-586, mixed-endpoint-261213-v1.0, sections
2-5: use the positive fixed-C,D count D^(5/8) before multiplication
by the time kernel, not the free-input conclusion on moving waves.
The Tidor-Yu graph input remains exactly the one audited above.
R-585, classii-weak-limit-261121-v1.0, sections 1-4 and R-584:
bounded H2 order and L4 reservoir with convergence along the selected
K/2K subsequences. EXCH-013 is used as a guide to force duality,
rederived here. EXCH-011 supplies no nonlinear stability theorem.

- SATISFIED: same original real variational gradient, positive floors,
  zero shell bias, P1 parameters, EXCH-001 exchange and physical box;
  normalized pairing and Fourier basis on the side-16 torus.
- SATISFIED: exactly the R-586 scalar mixed coefficient and mask for
  its spatial counting bound. The fields themselves solve the full
  vector system; no invariant scalar plane is assumed.
- SATISFIED: fixed finite canonical time, only rectangular Fourier
  cutoff removal at fixed volume. In the obstruction each smooth
  preparation is fixed before taking an R-585 subsequence. No exchange
  of limits, equilibrium or legacy input. No collision count inferred
  from a derivative bound or a finite sweep.
- DOES-NOT-APPLY: high-regularity one-dimensional local well-posedness
  in Onodera, arXiv:2411.00452v1, Theorem 1.1, does not give this
  three-dimensional energy-class transfer. No such import.

Independent checks: source replay for R-585, EXCH-013, R-586;
real-generator and complex-mode calculations, signed versus absolute
slots and limiting paths reviewed separately. Residual proposition:
derive the three profile bounds and exhibit or exclude a uniform
L2-quadratic estimate for a separated derivative slot. A signed
joint quadratic estimate requires an additional argument.

### EXCH-018: joint variation, comparable-radii submask only

R-587 section 1 supplies the common-time product identity; section 3
allows passage on joint R-585 subsequences. No separated derivative
bound or extra phase law is imported. R-586 section 5 is used only
for the decreasing-rank argument and its source: Tidor and Yu,
arXiv:2407.20221v3, Theorem 5.2 p.16, https://arxiv.org/pdf/2407.20221v3.
SATISFIED on the fixed-ratio submask: finite tagged point sets in
dimension three and fixed-degree polynomial tests without the missing
amplitude support. EXCH-018 derives the new constant-size forbidden
rectangle hypothesis by divided differences and integer volumes.
The Ramsey extraction is explained in the proof. No other external
or legacy input. NOT ESTABLISHED uniformly as the small-to-output
squared-radius ratio tends to zero. Independent algebra reconstruction
and hostile review covered the compact regime only. No PDE uniqueness
or claim upgrade.

### EXCH-018B: joint variation through vanishing radius ratios

R-587 sections 1 and 3: preserve the product and joint passage.
EXCH-018: SATISFIED only on each fixed comparable submask, never
summed over degenerating ratios. Tidor and Yu, arXiv:2407.20221v3,
https://arxiv.org/pdf/2407.20221v3, Theorems 1.3, 2.1, 5.2
and Lemma 2.4: SATISFIED for the underlying bounded-complexity
semialgebraic pair graphs on finite tagged point sets in R^3.
Geometric cell tests use only bounded-degree inequalities. A
selected exceptional vertex set need not be definable. The missing
amplitude support is not a graph input. Arbitrary marked edges
are NOT covered directly by Theorem 5.2: R-588 section 2 derives
the variant from the partitions and crossing estimates used on
pp. 16-18. The rectangle exclusions and uniform direction sum
are proved locally, not imported. No external PDE theorem,
source identification or uniqueness claim is inferred.

### EXCH-019: full vector difference, signed residual

SATISFIED: R-585 sections 1-3 fix the normalized real variation,
the original Hamiltonian, the side-16 torus and the actual weak
limits. EXCH-011 positive_reservoir_reduction applies to those
limits, not to the projected reservoir. EXCH-013 weak_path_proof
gives dual difference control after removing the kinetic symbol.
EXCH-015 angular supplies the fixed-shell argument rechecked in
section 4. R-588 sections 1-7 and their two geometric inputs
supply only the positive spatial bound on the identical mask;
its Tidor-Yu dependency and limits are recorded immediately above.
The signed scalar result alone does NOT supply a vector bound.
No further external or legacy theorem is imported. Independent
checks cover the real-pairing sign, both floors, the zero mode,
low-output weak increments and convolution before time restriction.
The remaining signed band estimate in R-589 section 7 is UNPROVED.

### EXCH-020

R-590 uses the original forces and weak estimates of R-585,
R-587 and R-589, with no transfer of free evolution to coefficients.
Bourgain and Demeter, [The proof of the l2 decoupling conjecture](https://arxiv.org/pdf/1403.5335),
v3, Theorem 2.2 and (9), pp. 4-5: use n=4 and p=10/3 on
compact elliptic quartic graph patches away from zero. Separation
1/K, parameter K^-2, ball radius comparable to K^2. Section 5
checks periodic repetition, recentering and the exact lower-order
phase on K^-2 windows. Section 6 pays for shorter windows by
localization and interpolation. The epsilon loss is retained.
Neither a uniform shifted slab bound nor nonlinear uniqueness
follows from this import. Onodera [arXiv:2607.06301](https://arxiv.org/abs/2607.06301)
is not used: one spatial dimension and higher regularity do not
match the present three-dimensional H2 weak class.

### EXCH-021

Target: R-590 section 8 with all smaller frequencies together.
Bounded search: subcritical discrete restriction, lattice cap
energies and periodic shell decoupling. The legacy IR-bound
decoupling references are not a shifted-slab input. R-588's
unshifted, narrower tolerance is not a license to replace this
test. No prior result identified here supplies its uniform bound.

APPLIES to the intermediate upper estimate only:
Kinoshita, Nakamura and Sanwal, [arXiv:2212.01805](https://arxiv.org/pdf/2212.01805),
Theorem 1.7, (1.12)-(1.13), p. 7. SATISFIED: ordinary integer
angle torus, d=3, p=4, unit radial shells with center comparable
to the larger dyadic size and finite ball covering at that same
size. The exact Taylor remainder in R-591 section 6 is bounded
on each bin after division by N^2. Recenter each auxiliary unit
interval before expansion. The quadratic phase slope is comparable
to one; no physical time change. The import is an L4 bound with
epsilon loss, not a quartic PDE theorem. R-590 sections 5-6
apply to the larger-input tail with the original symbols and
Gaussian majorant; neither proof removes epsilon. Independent
checks addressed the minus sign and arbitrary shifts, ball
covering, low bin summation and finite scale versus uniform
limit. The simultaneous lossless smaller-input range in sections
2-5 is proved directly. No sharpness or novelty inference.

## T-055-GEO-001 (2026-12-13)

The [geometry review](../../strategy/physical-candidates/T-055-GEO-001-review-v1.md) separates
Kelvin and WP interface optimization, templated monodisperse foam,
A15 copolymer stability and photonic geometry from the TECT question.
NOT APPLICABLE as theorem inputs: no equal-volume cells, imposed
walls, stretching entropy, dielectric operator or dissipative
Swift-Hohenberg dynamics in the fixed EXCH functional. Related
periodic cubic-quintic pattern and second-harmonic searches did
not supply this constrained classification. No novelty inference.
APPLIES: R-158 sections 2-3, unchanged P1 symbol and positive
remainder; R-579 section 2, same full finite ellipsoid, charge,
real polarization and doubled mode, not a claim about shape.
R-592 derives the shape from the signed parity projection,
angular bound and equality cases. No new physical source.

## T-055-GEO-002 (2026-12-13)

**Method comparison only.** TECT-YM working records TY-CLM-1049 and
TY-CLM-1050 (XPL-1351-R1 and XPL-1352-R1, TY-EVT-1179 for the latter)
are local uncommitted snapshots, with individual note hashes in the
[contract](../../strategy/physical-candidates/T-055-GEO-002-contract-v1.json). The Kelvin directions
index a Gram comparison in a four-dimensional Euclidean SU(2) Wilson
problem. These estimates concern compression and winding leakage, not
formation of a spatial structure. Their independent mathematical audit
was pending. Keep coupled blocks before estimating them: here that
means retaining the full polarized density and reservoir system.
No spectral constants, transfer, time, source authorization or theorem
are shared. No modifications to the other project.

**Analogy only.** [Formation of matter-wave soliton trains](https://arxiv.org/abs/1703.04662)
motivates separating modulational amplification from mature pattern
selection. It does not supply an experimental EXCH realization.
[Fourier-Taylor parametrization](https://arxiv.org/abs/1601.00307)
provides related invariant-chart methodology for parabolic equations;
its PDE hypotheses do not transfer to this Hamiltonian. R-593 proves
the mixed-order resolvent estimate and nonlinear recursion directly.
The moving-reference contraction is derived at fixed cutoff only.
The search found no exact replacement for this calculation; no priority
or novelty inference. R-579's pure-reservoir instability is not the
mixed-state mechanism. R-592 supplies the comparison with the actual
global minimum, not a linearization about the excited state.

### 2026-12-13 -- T-055-GEO-003 / R-594: shell triangles and dynamics

The [Alexander-McTague argument](https://courses.physics.ucsd.edu/2020/Spring/physics239/GOODIES/WC_Alexander.pdf)
suggests examining closed wave-vector triangles, while the
[1999 reassessment](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.59.5613)
warns against universalizing a crystal preference. Equilibrium
free-energy comparisons do not imply time-dependent gain under
the constrained EXCH Hamiltonian. The symmetry analogy supplies
neither the coefficient nor its sign. R-593 supplies the analytic
family; R-594 derives the projected forcing, sharp phase optimization,
matched linear control, seed dependence and recurrence separately.
No imported cell law, B3 premise or novelty claim.

### 2026-12-13 -- T-055-GEO-004 / R-595: two growing shells

Bounded search for two-shell phase-field-crystal competition,
110/200 ordering and slow transients. [Wu, Adland and Karma,
Phys. Rev. E 81, 061601 (2010)](https://arxiv.org/abs/1001.1349)
study a two-mode phase-field crystal model for FCC ordering.
DOES-NOT-APPLY to this gain comparison: different density stars,
functional, dynamical and ensemble assumptions. No sign or response
coefficient imported. No matching mixed EXCH estimate identified
in the legacy/result and failure searches. R-593 supplies finite
spectra and observability; R-594 supplies the fastest comparison,
not mixed coefficients. R-595 derives these from the original
Hamiltonian and checks them against scalar energy polarization.
No priority claim, equilibrium identification or legacy B3 premise.

### 2026-12-13 -- T-055-GEO-005 / R-596: periodic peak stability

Bounded search for protected Delaunay simplices, Voronoi incidence
under perturbations and BCC cells. [Boissonnat, Dyer and Ghosh,
The stability of Delaunay triangulations](https://arxiv.org/abs/1304.2947)
give a related stability framework, not the extraction of sites
from this Hamiltonian. NOT IMPORTED: genericity and protection
are not assumed, and the number of generators itself may change.
R-169 is a geometry fixture, not a source of peak positions or
dynamics; no archived claim supplies the transport. R-595 sections
2 and 7-8 apply to the stated fixed-cutoff preparations. The new
proof uses cosine-coordinate curvature, a shell-8 propagator and
an exact two-coset distance test. Geometric and dynamical checks
are separate. No external selection law or priority claim.

### 2026-12-13 -- T-055-GEO-006 / R-597: saddle drop and lifetime

Bounded search: peak prominence, mountain pass, merge tree and
diagram stability. [Cohen-Steiner, Edelsbrunner and Harer, Main
Theorem](https://doi.org/10.1007/s00454-006-1276-5) controls
diagram distance for continuous tame functions on triangulable
spaces. Continuous torus data: satisfied; tameness: unassessed
and not used. NOT IMPORTED: neither a labeled saddle nor a
time derivative or lifetime follows from that bound. No archived
legacy argument supplies these. Apply R-596 sections 2 and 6-8
only to the same exact preparation and time window. Prove the
global pass and time cover directly; independently reconstruct
the angular Hessian, test alternate paths and the vanishing
seed limit. No external theorem or priority claim.

### 2026-12-13 -- T-055-GEO-007 / R-598: asymmetric recurrence

Bounded search for parametric Morse stability, peak prominence,
mountain passes and legacy transfer. [Cohen-Steiner, Edelsbrunner
and Harer, Main Theorem](https://doi.org/10.1007/s00454-006-1276-5):
continuous torus functions satisfy the domain condition;
tameness is unassessed and unnecessary. NOT IMPORTED: diagram
distance alone gives neither a labeled moving pass nor matched
dynamics. No legacy source supplies these. Use R-597 away from
its transition times, R-595 section 7 for the exact level
corrections and R-593 for the shell blocks. Prove the local
pass deformation, full-field control and asymmetric witnesses
directly. Audit the signed Fourier invariant and cutoff order.
No physical selection or originality claim.

### 2026-12-13 -- T-055-GEO-008 / R-599: generated response

[Teschl, Ordinary Differential Equations and Dynamical Systems](https://www.mat.univie.ac.at/~gerald/ftp/book-ode/ode.pdf#page=59),
regular perturbation around (2.55): finite smooth dependence
is applicable locally at fixed cutoff with the positive floors.
NOT IMPORTED for the logarithmic interval, shell coefficient
or exact levels. The bounded legacy search on shell eight,
quadratic mode coupling and harmonic generation supplied none.
Use R-593 to R-598 for the native blocks and comparison only.
Compute the projected cubic variation directly and bound the
growing-time error and full density geometry separately.

### 2026-12-14 -- T-055-GEO-009 / R-600: verified nonlinear onset

[Breiding, Rose and Timme, section 3.1](https://arxiv.org/pdf/2011.05000#page=6):
comparison with interval root testing, not an import of
polynomial system certification for a rational integral. The
finite scaled map has a nonsingular lift and positive floors;
the nonpolynomial spatial integral and a continuous-time
first event require additional error bounds. No direct legacy
match for the shell-eight transition or first peak birth.
Prove contraction, alias tails and defect propagation in
the note. Independently check gradient signs and space-time
scales with a periodic FFT. No external priority claim.

### 2026-12-14 -- T-055-GEO-010 / R-601: labeled peak versus all paths

[Cohen-Steiner, Edelsbrunner and Harer, Main Theorem](https://math.uchicago.edu/~shmuel/AAT-readings/Data%20Analysis%20/Stability.pdf#page=3)
compares persistence diagrams by a uniform function error.
The torus is triangulable and the readouts continuous. No
tameness premise or diagram matching is needed or imported:
a bottleneck bound alone does not identify these sites, the
attaining pass or the duration in Hamiltonian time. Use the
R-597 definition and prove the exit inequality, optimizer
switch and actual loss directly. No matching native lifetime
certificate in the bounded legacy search. No priority claim.

### 2026-12-14 -- T-055-STATE-001 / R-602: phase and momentum

[Khesin, Misiolek and Modin, Theorem 2.4](https://arxiv.org/pdf/1807.07172#page=5)
is a comparison, DOES-NOT-APPLY directly: compact connected base
satisfied, scalar nowhere-zero projective wave function not the
allowed weighted vector pair with nodes. No symplectic identification
or global phase chart imported. The finite Fourier separation proof
uses one nonzero patch and polynomial uniqueness. R-578 supplies
the global finite flow and R-593 sections 2-3 the same stationary
point, floors and full Hessian; the energy expansion is checked
separately by direct substitution. The hostile tests cover weights,
normalization, translation and zeros. No uniform inverse, physical
state, legacy import or novelty priority.

### 2026-12-14 -- T-055-STATE-002 / R-603: relative sign and resolution

[Markowich and Sierra, Proposition 1](https://arxiv.org/pdf/1805.04161#page=4)
is a scalar comparison on an open component of positive density.
DOES-NOT-APPLY as a theorem for a periodic weighted vector pair or
the exact projected EXCH levels. No weak evolution result is imported.
R-602 supplies the finite inverse and register; R-593 sections 2-3
supply the same initial levels and Pauli convention. Opposite sign
lobes, finite energy repair and an orbit gap require new checks here.
Independent Laurent sums and hostile checks cover dispersion, both
floors, zero sets and order of approximation. No matching legacy
input in the bounded index lookup; no priority claim.

### 2026-12-14 -- T-055-STATE-003 / R-604: reference versus readout

[Alexeev et al., section 2, Lemma 2.1](https://arxiv.org/pdf/1210.7752#page=3)
compares complex amplitudes by polarization. APPLIES as elementary
complex algebra; four-phase expansion checked here. DOES-NOT-APPLY
as a stability theorem: no assumed spanning measurement frame,
random probes or single-weight orbit for this EXCH pair. No external
estimate imported. Bounded legacy and strategy search for phase
retrieval / low-mode reference / cross-site coherence found no
applicable EXCH certificate. R-593 supplies the homogeneous minimum;
R-603 sections 2-3 supply a smooth profile with strict endpoint signs.
The normalized Fourier bank, weighted interference bounds and exact
two-harmonic obstruction are proved here. Rational and hostile review
cover sign, normalization, nodes, odd moments and fixed list before K.
No empirical or priority claim.

### 2026-12-15 -- T-055-STATE-004 / R-605: native histories

[Huang, arXiv:1707.08548v5, Theorem 1.2 and Lemma 2.1](https://arxiv.org/pdf/1707.08548v5)
is a hyperplane unique-continuation comparison. DOES-NOT-APPLY
verbatim: fourth order and local derivatives through four are
satisfied on the regular interval; global transverse Euclidean L2
is not given for periodic fields. No external bound is imported.
Instead section 6 proves a uniform complex-root estimate on the
cut torus; a separate commutator check tests signs. Bounded legacy
and strategy search (Carleman / unique continuation) gave no direct
native observability result. R-585 supplies only the variational
identity, not compactness for these repaired data. R-604 sections
4-5 supply the joint levels and the sign support; R-603 supplies
the real polarization factor. Common time, real-channel work,
slab propagation and the uniform return are checked anew.
No priority or experimental claim.

### 2026-12-15 -- T-055-STATE-005 / R-606: observation bandwidth

R-605 section 1 is a fixed-recipe comparison, not a uniform theorem
for moving reservoir support. Its comparison with Huang does not
supply a finite spatial readout. R-603 section 2 supplies the exact
two energy signs, R-604 section 2 the homogeneous trial, R-585
section 2 the real variation only. No limiting equation or unique
continuation is used here. The Fourier kernel derivative estimate
and orthogonal probe bound are derived in sections 4 and 6 from
finite sums, Cauchy--Schwarz and orthogonality. No external dynamics
theorem, instrument evidence or priority claim.

### 2026-12-15 -- T-055-STATE-006 / R-607: future low-band prediction

R-606 sections 3-5 supply the blind control, axial energy bounds
and Class-II coefficient estimates, not a prediction law or a time
margin for the new triad. R-603 section 2 supplies the unnotched
energy signs; R-585 section 2 supplies the variation only. Neither
R-605 fixed-recipe visibility nor a free-wave triad estimate gives
single-valued prediction on every joint-level fiber. Bounded searches
of candidate records and legacy readers for triads and resolved
prediction did not supply this step. We prove the projection lattice,
signed cubic mean, finite time bounds and factorization criterion
directly. No external closure theorem or priority claim.

### 2026-12-15 -- T-055-STATE-007 / R-608: conjugate response

The R-606 rectangular projection and R-607 axial bootstrap are
reused in their finite domains only. The Fourier sum inequality,
integration by parts and testing a fixed projection are elementary.
The new model-specific step is cancellation of the common order
derivative while retaining the phase square in the measured
conversion. No outside closure theorem, empirical detector or
novelty claim is used.

### 2026-12-15 -- T-055-STATE-008 / R-609: exact prediction rank

Target: a cutoff-independent real dimension for exact low histories.
R-578 sections 1-2 supply smooth finite flow and conservation. Use
the P1 reference functional, not the mismatched executed residual.
R-585 section 2 supplies the full static variation only. R-603
section 2 supplies the unnotched energy formula on the R-593 level;
R-608 section 1 fixes the record. Same periodic box, floors, exact
projections, normalized observation, levels and native time: SATISFIED.
The separate R-608 time margin is not inherited. Local implicit and
inverse function theorems apply only at a nonzero energy derivative
and an invertible finite minor, respectively (note sections 2, 5).

APPLIES: [Hatcher, Algebraic Topology, Theorem 2B.3, p. 172](https://pi.math.cornell.edu/~hatcher/AT/AT.pdf#page=181).
Use only openness of the image of a continuous injection of an
open Euclidean set into the same dimension. Open N-cell, continuous
encoder and zero padding: SATISFIED. Injectivity is conditional on
the prediction hypothesis and contradicted by empty interior. This
standard topology input is not re-proved or Lean-certified. A search
of current claims, candidate and legacy readers for invariance of
domain, Borsuk-Ulam and observability rank supplied no model-specific
theorem. Generic rank tests alone do not establish this EXCH minor.
Internal independent and hostile checks addressed the phase sign,
regular energy repair, lower differential orders, clipped harmonics
and nonuniform K dependence. No continuum import or priority claim.

### 2026-12-15 -- T-055-STATE-009 / R-610: finite tolerance

Target: uniformly approximate all native low histories in absolute
coefficient error from fixed-width continuous initial information.
The R-578 reference Hamiltonian, R-585 section 2 real variation,
R-593 level, R-602 momentum convention and R-609 data definitions
apply unchanged (same three-torus, floors, boxes, reference and
native time; SATISFIED). R-609's exact rank alone DOES NOT APPLY
as an accuracy obstruction. The R-606 axial cosine reduction does
not include the needed second hard edge. Bounded local searches
of the C6 notes, strategy and legacy readers for Borsuk, modulated
energy and relative Hamiltonian supplied no whole-history estimate.

APPLIES: [Hatcher, Algebraic Topology, Corollary 2B.7](https://pi.math.cornell.edu/~hatcher/AT/AT.pdf#page=185).
Only the antipodal coincidence for a continuous map from a real
d-sphere into d real coordinates is used. Hypotheses SATISFIED
on the pivot sphere at each finite cutoff; d=0 direct. No decoder
regularity or external PDE theorem. Standard finite implicit
function theory applies by the strict energy derivative; Sobolev
product bounds apply to smooth comparison profiles, not assumed
uniformly smooth solutions. Topology is not Lean-certified.
New work: the sign, exact missing partner and balanced marker,
response minor, relative error estimate and fixed-grid transfer.
Internal independent and hostile review tested these steps,
including the unscaled norm, physical derivative factor and order
of choices. No physical instrument or novelty claim.

### 2026-12-15 -- T-055-STATE-010 / R-611: finite accuracy without momentum

Target: a cutoff-independent number of equal-time collective responses
for the entire low P, sigma and W history in the uniform absolute norm.
R-578, R-585 section 2 and R-610 sections 1-3 apply to the real gradient,
positive floors, boxes, level, native time and plane-wave energy repair
(SATISFIED). R-585 common-data compactness is NOT an input. R-610's
current lower bound DOES NOT APPLY to the reduced output. Bounded search
for Koopman, analytic vectors, Gevrey, equicontinuity and observable
closure under C6 notes, physical candidates and archive/legacy supplied
no such fixed-width theorem. The Q3LOCK hit is a different model.

APPLIES: [Veretennikov and Veretennikova, Theorem 4, cube](https://arxiv.org/pdf/1507.05235v2#page=7).
Finite real dimension at each K, smooth global functions, affine box and
finite derivative order are SATISFIED. Only simultaneous polynomial
approximation through that order is used, not a rate uniform in dimension.
The note independently derives it by binomial differences.
DOES NOT APPLY: [Korda and Mezic, section 6, Theorem 5](https://arxiv.org/pdf/1703.04680v4#page=13).
Finite-horizon L2 prediction as the approximation space grows does not
provide a worst-case fixed scalar count across K. No sampled dictionary,
invariant probability measure or convergence conclusion imported.

Residual proof: hard-mask time modulus, static response selection,
precision bound and exact one-point counterexample. Check projection
sign and derivative factors, fixed-K smoothness versus uniform bounds,
and the order of width, precision and cutoff. Internal review only.
The information result is not an apparatus or novelty claim.

### 2026-12-20 -- T-055-STATE-011 / R-612: total order

Target: a simultaneous uniform bound on scalar count, interval
precision and raw polynomial degree. R-610 section 3 and R-611
section 2 apply to the original level and masks (SATISFIED).
R-611's degree-free search DOES NOT supply a uniform degree.
R-610's momentum derivative is not a target here.

Method comparison: [Mossel, O'Donnell and Oleszkiewicz, section 3](https://arxiv.org/pdf/math/0503503).
Low-influence replacement for multilinear polynomials motivates
the test, but small influences are NOT GIVEN and a scalar comparison
alone does not deliver simultaneous exact signs. No theorem imported.
Sections 7-9 derive common restrictions, a vector smooth replacement
bound and the Gaussian small-interval estimate, including constants.

Residual proof: preserve shell and linear encoding through Fourier
repair, and retain a fixed signal after high moments match. Neither
a detector nor a priority claim follows from this internal review.

### 2026-12-20 -- T-055-STATE-012 / T-131: reservoir readout eligibility

Target: a saturating bounded response to the actual EXCH reservoir
amplitude, not just a bounded detector output. R-612 did not test
nonpolynomial channels. R-611's one-point obstruction (M >= 1)
is relevant only in that precise spatial order.

APPLIES-CONDITIONALLY: [Mortlock et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC12804730/),
Detection of single molecules and Reconstruction of the molecular
density, Figs. 1-2. Pair loss motivates binary parity imaging in
the native trapped gas. The Poisson assumption is not an EXCH
state law. Lattice sampling, number units, occupation range,
efficiency and error transfer to EXCH are NOT ESTABLISHED.
DOES-NOT-APPLY: [Wang et al., Eq. (2)](https://arxiv.org/pdf/1003.2583#page=3):
varying probe fluence is not varying the molecule number per pixel.

See the [eligibility review](../../strategy/physical-candidates/T-055-STATE-012-assessment-v1.json)
for the joint-moment control, assumptions, exact scope and
remaining calibration. Neither detector nor prediction is admitted.
No external theorem, raw calibration or tier change.

### 2026-12-21 -- T-055-STATE-013 / T-132: regional calibration

APPLIES-CONDITIONALLY: [Mortlock et al., Fig. S1](https://arxiv.org/pdf/2506.12329#page=13)
estimates dense-site discrimination error from fitted overlap. Repeated
images of pinned atoms test motion or loss after preparation. Neither
provides pre-loss parity labels for each EXCH region.
DOES-NOT-APPLY as matched rates: [Raghuram et al., Methods](https://arxiv.org/pdf/2604.00745#page=8)
report a background control with return transfer omitted in another
experiment. No regional false-negative or joint error law follows.

See the [identification and error test](../../strategy/physical-candidates/T-055-STATE-013-assessment-v1.json).
No calibrated response, external theorem or physical promotion.

### 2026-12-26 -- T-055-STATE-014 / T-133: a three-time test

Target: exact R-607 present and signed covariance over the whole
relative phase circle. R-607 sections 2-4 SATISFIED after the
Laurent and symmetry check. R-608 sections 4-6 APPLY ONLY to the
axial sum and weak derivative tests; its two-mode reduction FAILS
here. Same finite masks, floors, period, level, normalization and
time. No cutoff limit or experimental transport.

[Berkeley Stat 205B, definition 1.1](https://www.stat.berkeley.edu/users/pitman/s205s03/lecture1.pdf#page=1)
gives the Markov criterion for the three sampled times; conditional
factorization is shown directly, with a bounded real lower-band
observable and the exact middle record. No stationarity theorem.
No matching model-specific result found in the bounded legacy
and candidate text search for conditional covariance, conditional
independence, three-time and triad phase. No priority claim.
Residual: extend the dynamics to the phased nine-index box, isolate
the common drift and control joint perturbations. See
[sections 3-7](notes/phase-memory-261226-v1.0.tex.txt) for the
signed, domain and cutoff checks. Independent internal review only.

### 2026-12-27 -- T-055-STATE-015 / T-134: varying exact presents

R-593 section 2 and R-603 section 2 APPLY to the radius bracket
and energy signs. R-613 sections 3-4 APPLY after the four-wave
moment and Wiener checks, but its constant-present argument FAILS.
The two-mode reduction of R-608 is not used. No legacy analogue
was identified in a bounded conditional covariance / four-wave
conditioning search of archive/legacy and strategy/physical-candidates.

[Jackson, Theorem II.0.8](https://math.uchicago.edu/~alephnil/notes/MATH-314-notes.pdf#page=20)
is used only in the compact metric, standard Borel case: the preparation
is a product of two circles and a closed interval, and the finite
record is Borel by the first-zero test. Uniqueness is only almost
sure. The symmetry and support arguments are given directly in
[section 3](notes/four-wave-261227-v1.0.tex.txt). The Markov criterion
is unchanged from R-613. Independent moment, time and noise checks
are internal. No external priority, calibration or continuum claim.

### 2026-12-27 -- T-055-STATE-016 / T-135: single-read prediction

R-614 sections 2-4 APPLY to the preparation law, observable selection,
paired slope and full time envelope. R-613 section 3 supplies the
axial equation, not a globally constant drift. Covariance alone
is INSUFFICIENT. Section 2 of [the proof](notes/one-past-261227-v1.0.tex.txt)
reconstructs the correction from the present; sections 3-4 give the
direct information bound and hostile masking. No external minimax
or smoothness theorem is imported. A bounded one-past, single-past
conversion and readout-minimax search in archive/legacy and
strategy/physical-candidates found no reusable proof. Independent
internal information and drift checks only. No priority claim.

### 2026-12-27 -- T-055-STATE-017 / T-136: population precision

R-580's integrated current APPLIES after division by volume; its
instantaneous imaginary quadrature is NOT the R-615 real signal.
R-593 and R-603 supply the fixed energy and scaling, R-607 and
R-608 the axial and weak-test method (not a two-mode reservoir),
R-613 the disk estimate, R-614 the whole law, R-615 the comparison
risk and present-derived correction. [Sections 2-7](notes/past-charge-261227-v1.0.tex.txt)
supply new finite bounds and an explicit different readout.
No external theorem, unproved calibration or legacy formula imported.
Bounded past-population, one-past-charge and population-minimax
lookup in archive/legacy and strategy/physical-candidates produced
no reusable proof. Internal independent estimates, mask enumeration
and hostile review only. No novelty or external review claim.

### 2026-12-28 -- T-055-STATE-018 / T-137: fixed-wave refinement

Target: a common finite-time separation for the same two initial fields.
R-614 sections 2--3 APPLY to static moments by integer covering with
fixed N and identical energy repair. R-607 section 3 axial evolution
DOES NOT APPLY once K reaches N. R-610 sections 7--8 APPLY to the
new smooth tangent path after bounding its defect in the full boxes.
R-584 and R-585 supply energy control and fixed-input compactness, not
limiting uniqueness. [Sections 3--5](notes/fixed-wave-261228-v1.0.tex.txt)
check sign, volume, clipping and independent cutoff quantifiers by two
estimates; scalar and finite mask tests only. No R-616 detector import.
A bounded archive/legacy and strategy/physical-candidates search for
fixed waves, fixed carriers and common-data conversion found no
reusable solution of this question. No external theorem, priority
claim or external review.

### 2026-12-28 -- T-055-STATE-019 / T-138: same-field convergence

R-617 sections 1--2 APPLY to the fixed profiles and section 5 to the
paired gap on a possibly shorter interval. R-585 section 2 supplies
the variational form, NOT uniqueness. R-610 sections 7--8 supply an
asymmetric identity, not smoothness of the evolved reference. See
[sections 2--5](notes/fixed-limit-261228-v1.0.tex.txt) for the new velocity
bound, nonlinear tail and two actual-flow comparisons. Bounded
archive/legacy and strategy/physical-candidates searches for shifted
or mean Hessian, velocity energy and fixed-wave convergence supplied
no matching proof. No external flow result or novelty claim.
Internal independent comparison shares regularity and defect estimates. Hostile sign, floor, projection and derivative-loss checks. Finite exact samples and seven scalar Lean lemmas only. No external review.

### 2026-12-28 -- T-055-STATE-020 / T-139: matched high-mode stability

R-617 sections 1--2 and 5 APPLY to the reference event and gap.
R-618 sections 3--5 supply smooth estimates ONLY for the reference.
R-578 gives global weighted phase symmetry and finite conservation.
R-584 section 1 supplies static coercivity, NOT compactness for moving
inputs. R-610 sections 7--8 supply the relative identity, with the
charge shift and H2 velocity tests rederived in
[sections 4--6](notes/rough-gap-261228-v1.0.tex.txt). Sections 2--3
construct the exact constraints. Bounded archive/legacy and physical
candidate searches for high-frequency tails, rough perturbations and
relative energy found no matching proof: Math194 geometry and EXCH-009
reservoir tails do not imply this gap. No external theorem or priority claim.
Independent identity via weighted phase symmetry, sharing coercivity and reference bounds. Internal hostile controls: 9N resonance, wrong charge and concentrating tails. Exact finite algebra and seven partial Lean lemmas; not external review.

### T-055-STATE-021 -- R-620, one past population

R-616 sections 4 and 6 supply static symmetry and moment inputs, not its moving-edge dynamics. R-617 sections 2 and 5 specify the event and reference slopes. R-618 sections 3--5 control the smooth reference. R-610 sections 7--8 and R-619 sections 4--6 supply the relative comparison, not the centered estimate. Sections 2--6 of the new note handle both masks and rough perturbations. No instrument assumption or external theorem is imported; no priority claim.

### T-055-STATE-022 -- R-621, explicit local budgets

Use only the A1 proposed reference and R-585 section 2, including both regularizers and the mixed tensor. R-604 and the carrier-band note motivate the homogeneous trial rechecked here. R-617 section 2 fixes the matched event; R-618 sections 2--4 and R-619 sections 4--6 give identities but no numerical horizon. R-620 sections 2--3 and 5--7 supply the two masks and risk comparison, not the fixed-scale bound. The new input is the independently fixed contract and explicit constants in sections 2--7 of the new note. No legacy substitute, device, external dynamics or priority claim.

### 2026-12-28 -- T-055-STATE-023 / T-142: population precision admission

R-619 fixes the full perturbation family. R-620 sections 1, 5--7 fix
the observation and risk. R-621 supplies a sufficient tolerance for
one analytic witness, not a measured error. No tolerance is inferred
from the target inequality. Zhang and Nagata probe conversion but not
the required same-trajectory prior read. Gokul measures free atoms in
an open system. Holland measures conditional occupancy survival.
Circuit controls do not provide a joint calibration. See the
[public source crosswalk](../../strategy/physical-candidates/T-055-STATE-023-assessment-v1.json)
for original sources, locators, non-transfer tests and reentry conditions.
No admissible precision found in this bounded review. No lag comparison,
smaller example, negative theorem, tier change or detector adoption.

## T-055-STATE-024: original charge, not a Wilson inference

The R-617 section 2 pair, R-585 section 2 variation and R-618 sections 2-4
comparison match the original periodic Hamiltonian, masks and time.
R-620 section 3 checks the signed fifth moment only. The first transport
coefficient needs a new commutator and two projection estimates.
The difference method in TY-CLM-1107 motivated a comparison only: no
Wilson state, bound, clock, evidence grade or detector is an input.
See [certificate](../../strategy/physical-candidates/T-055-STATE-024-result-v1.json) for the source pins,
independent coefficient collection and unproved reach.

## T-055-STATE-025: a fixed gap under rough asymmetric perturbations

Same P1 / EXCH-001, both floors, three-dimensional periodic side 16, K/2K,
mean norms, initial full box 6 and original time: SATISFIED. R-617 section 2
and R-622 sections 1, 2, 9 identify the exact references, weighted
continuity law and fixed local gap, not a perturbed Taylor expansion.
R-619 sections 4--6 apply at the same levels to each reference on T_7
(the phases maximize the excursion at a=1/100); import only its relative
energy estimate. R-618 sections 3--4 smoothness is SATISFIED for those
references, UNASSESSED and not used on arbitrary perturbed reservoirs.
No volume, thermal or physical limit. No detector or external theorem input.

A bounded search of selected legacy files and C6 notes for sixth harmonic,
sixth axial charge and sixth transport found the R-622 baseline, not a
rough stability theorem for this test. New work: exact asymmetric repair,
same-time gap, weighted cutoff errors and the boundary without localization.
Replay both parent verifiers, check mode support and symmetries separately,
and test wrong weights, sharp faces and misplaced quantifiers. See
[contract](../../strategy/physical-candidates/T-055-STATE-025-contract-v1.json)
for raw pins. This is not an originality claim.

## T-055-STATE-026: finite invariant correlations versus an orbit hypothesis

Target: a sufficient noisy initial certificate of the R-622 local signed gap.
SATISFIED: the R-622 sections 1 and 9 pair, both P1 floors, EXCH-001,
three-dimensional periodic side 16, mean conventions, K/2K masks, original
time and H,Q. SATISFIED: R-619 sections 4--6 only compare a finite solution
at those levels to its own smooth reference. R-623 section 1 individual
field matching is UNASSESSED on general accepted inputs: reuse sections
4--5 explicitly after two independent constant symmetry alignments,
not the restricted theorem by assertion. R-623 sections 2--3 supply
nontrivial examples. No exchange of time, volume or rough limits.

The C6 notes and selected legacy search for bispectrum, invariant triad
and invariant sixth-harmonic tests yielded no ready-made admission proof.
R-604 finite-sample inversion and R-612 global prediction are different
questions, not inputs. No external result or novelty claim. The new steps
are spectral mass accounting, phase control, a polynomial degree obstruction
and a noisy inner/outer implication. Replay R-623; independently test phase
weights, negative modes, missing closure constraints and cutoff-independent
budgets. See [contract](../../strategy/physical-candidates/T-055-STATE-026-contract-v1.json).

## T-055-STATE-027: nodal aliases and transport

SATISFIED: R-622 sections 1, 2 and 9, unchanged periodic masks, weights,
levels, two floors, exact O and original time. R-624 section 1 fixes the
witness quantifier and both labels. Its charged readings are NOT available.
R-585 section 2 is used for the actual Class-II variation; R-584 section 1
for coercivity. Common projected initialization of R-584 is VIOLATED on
the path: reprove the comparison using sections 2--3 with initial L4
convergence only. R-619 sections 4--6 compare to a smooth reference only
at the ordinary endpoint. The opposite endpoint uses a transported
observable estimate, not rough uniqueness.

The selected legacy and C6 note search for nodal sign, flip and phase
yielded no ready transport test. No external or legacy theorem is used.
New steps: fixed-band exact repairs, sign of the shift-six tail, nonlinear
transfer and a current-corrected path. Independently check signs, masks,
derivatives, sharp projections and quantifiers. No literature priority claim.
[Contract](../../strategy/physical-candidates/T-055-STATE-027-contract-v1.json).

## T-055-STATE-028: one finite-range correlation after the nodal test

SATISFIED: R-622 sections 1, 2 and 9, R-624 sections 1 and 4--5:
same levels, exact O, original masks, time, both labels and witness order.
R-619 sections 4--6 and R-623 sections 4--5 apply by a fixed alignment,
not by assuming low-field matching. R-625 sections 2--5 supply an
adversarial sign. Its composite-only hypothesis is VIOLATED: one new
signed two-point scalar is read. No modification of dynamics is made.

Selected legacy and C6 note search for coherence deficit, distance-weighted,
two-point interference and finite-range phase gave no ready certificate.
No external or legacy theorem is invoked. New steps: weighted cell path
estimate, polynomial composite scores, near-node strip bound and noise budget.
Check wrap and nodal edges, anchor signs, overlap magnitude and uniform
estimates independently. No originality or experimental claim.
[Contract](../../strategy/physical-candidates/T-055-STATE-028-contract-v1.json).

## T-055-STATE-029: finite means, not continuous moments

SATISFIED: R-584 section 1 (statewise coercivity only), R-619 section 4,
R-622 sections 1 and 9 (first root, levels, exact O and frozen window),
R-626 sections 3--4 (two true order discrepancies only) and section 7
via R-624 section 5 and R-623 sections 4--5 (aligned comparison).
NOT USED: R-584 common-data tail convergence, R-626 whole-space
reservoir moment or polynomial tests. R-625 composite-only hypothesis
is VIOLATED by one signed bilinear output.

The selected legacy and C6 search for intercell fringes or finite
detector cells returned no earlier certificate. No external or legacy
theorem is used. New work: padded disjoint-cell quadrature, weak W
tests, one common template shift and a cell cover of the nodal mass.
Independent and hostile review check the mean normalization, ordered
pairs, labels and cover. No detector calibration or priority claim.
[Contract](../../strategy/physical-candidates/T-055-STATE-029-contract-v1.json).

## T-055-STATE-030: noisy low record at fixed detector budget

SATISFIED: R-584 section 1 and R-619 sections 4--6 give global
equal-level control; R-623 sections 4--5 and R-624 section 5 give
the same-cutoff estimates. R-622 sections 1, 2 and 9 fix the pair,
balance and window. R-626 section 4 uses only the reference masses
after scalarization. The detector is R-627 sections 1--2 and 6.
VIOLATED: exact O in R-627. Do not import its collinearity, exact
weighted mass, or vanishing initial sixth signal. Prove each replacement.
R-623 section 2 supplies the repair direction, not the new moment formula.

The selected legacy and C6 search for noisy low or old records and
intercell fringes found the prior R-627 question but no matching proof.
No external or legacy theorem supplies the new margin. Check transverse
leakage, the complex square, true initial cost and the signed repair
derivative independently. No priority or laboratory claim.
[Contract](../../strategy/physical-candidates/T-055-STATE-030-contract-v1.json).

## T-055-STATE-031: independent level tolerances

SATISFIED: R-584 section 1 gives coercivity state by state.
R-619 sections 4--6 give the shifted remainder and derivative.
R-622 sections 1, 2, 9 fix the pair, transport and reference gap.
R-623 sections 4--5 fix the transfer estimates and two sharp tails.
R-627 sections 2--6 and R-628 sections 2--5 fix detector and errors.
VIOLATED: equal F,q in the initial estimate and a priori bounds.
Do not import the equal-level conclusion. Pay both offsets and
continue the constructive estimates, including the K-dependent tail
coefficient without changing K1. Test actual level variation using
the real exchange term and the elementary inverse function theorem.

The selected legacy reference and C6 note search for level bands,
unequal charge and noisy energy yielded no prior matching proof.
No legacy or external model theorem is imported. The new test is
finite-flow admission, not detector calibration or a priority claim.
[Contract](../../strategy/physical-candidates/T-055-STATE-031-contract-v1.json).

## T-055-STATE-032: later density readback

SATISFIED: R-627 sections 2,4,6 specify means, geometry and precision.
R-628 sections 2--4 retain the same grid and C_U. R-629 sections
1--5 give the opposite-pair gap and coverage on the R-622 window.
NOT SUPPLIED: later readout separation, exact subcell recovery or
an instrument. Prove uniform error using nonnegative mass and the
smooth weight, without a dynamic regularity assumption.

The selected legacy reference and C6 note search for later density,
sixth readout and cell midpoint tests found no matching proof.
No legacy or external model theorem is imported. Compare worst-case
noise and a generic alias independently; no laboratory or priority claim.
[Contract](../../strategy/physical-candidates/T-055-STATE-032-contract-v1.json).

## T-055-STATE-033: two actual read times

SATISFIED: R-578 finite completeness and equations; R-584 section 1
and R-629 sections 1--3 for coercivity, both bands and synchronous gap;
R-585 sections 2--3 and R-622 section 2 for the real mixed variation
and canonical projections; R-623 for the shifted face argument;
R-630 section 2 for the conserved-mass cell error.
NOT IMPORTED: common-data compactness, assumed time smoothness,
a laboratory clock or a time response law. Derive a one-flow rate
and test both asynchronous and nominal intervals with hostile timing.
The selected legacy references and C6 note search for timing skew,
asynchronous reads and jitter did not supply this claim. No external
model theorem, calibration or priority claim.
[Contract](../../strategy/physical-candidates/T-055-STATE-033-contract-v1.json).

import Mathlib.Data.Real.Basic
import Mathlib.Algebra.Polynomial.Roots
import Mathlib.Algebra.Polynomial.Degree.Domain
import Mathlib.Algebra.Polynomial.Degree.Lemmas
import Mathlib.LinearAlgebra.Basis.Basic

namespace Tect.JetRank

theorem nonzero_sample (N : ℕ) (p : Polynomial ℝ) (ys : Finset ℝ)
    (hp : p ≠ 0) (hd : p.natDegree ≤ 2*N) (hc : 2*N < ys.card) :
    ∃ y ∈ ys, p.eval y ≠ 0 := by
  classical
  by_contra h
  apply hp
  refine Polynomial.eq_zero_of_natDegree_lt_card_of_eval_eq_zero' p ys ?_ (lt_of_le_of_lt hd hc)
  intro y hy
  exact Classical.byContradiction (fun hne => h ⟨y, hy, hne⟩)

theorem distinct_degree_independent {ι : Type*} (f : ι → Polynomial ℝ)
    (hnz : ∀ i, f i ≠ 0) (hd : Function.Injective (fun i => (f i).natDegree)) :
    LinearIndependent ℝ f := by
  classical
  apply linearIndependent_iff'.mpr
  intro s c hz i hi
  have he : (∑ j ∈ s, c j • f j).degree = s.sup (fun j => (c j • f j).degree) := by
    apply Polynomial.degree_sum_eq_of_disjoint
    intro x hx y hy hne heq
    have e : (c x • f x).degree = (c y • f y).degree := heq
    have h := Polynomial.natDegree_eq_of_degree_eq e
    have ax : c x ≠ 0 := (smul_ne_zero_iff.mp hx.2).1
    have ay : c y ≠ 0 := (smul_ne_zero_iff.mp hy.2).1
    rw [Polynomial.natDegree_smul _ ax, Polynomial.natDegree_smul _ ay] at h
    exact hne (hd h)
  rw [hz, Polynomial.degree_zero] at he
  have le := Finset.le_sup hi (f := fun j => (c j • f j).degree)
  exact (smul_eq_zero_iff_left (hnz i)).mp
    (Polynomial.degree_eq_bot.mp (eq_bot_mono le he.symm))

theorem lower_order (a b j : ℕ) (h : a+b < j) :
    2*a+2*b+1 < 2*j := by omega

theorem response_dimension (d N : ℕ) (h : N = d+4) : d+3 < N := by omega

end Tect.JetRank

import Mathlib.Data.Complex.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

open scoped ComplexConjugate

namespace Tect.EdgeCurrent

theorem phase_transfer (g : ℝ) (A d c l : ℂ) :
    -((-Complex.I * ((g : ℂ) * c + A^2 * conj d)) * conj l +
      c * conj (-Complex.I * (g : ℂ) * l)) = Complex.I * A^2 * conj d * conj l := by
  simp only [map_mul, map_neg, Complex.conj_I, Complex.conj_ofReal]
  ring

theorem quartic_support (s a p : ℝ) (ha : a^2 ≤ p*s) :
    s^2/4 + s*a + p*s/2 + a^2 ≥ s^2/8 - p*s/2 := by
  nlinarith [sq_nonneg (s + 4*a)]

theorem paired_edge (q : ℤ) (hq : 4 ≤ q) :
    -q ≤ 4-q ∧ 4-q ≤ q ∧ -q ≤ 3-q ∧ 3-q ≤ q ∧ q < 4-(3-q) := by omega

theorem charge (p r a t : ℝ) :
    (p-4*t^2-a)/2+a/2+(r^2+2*t^2) = p/2+r^2 := by ring

theorem error_barrier (D x y tol : ℝ) (h : D ≤ x+y) (large : 2*tol < D) :
    tol < x ∨ tol < y := by
  by_cases hx : tol < x
  · exact Or.inl hx
  · exact Or.inr (by linarith)

end Tect.EdgeCurrent

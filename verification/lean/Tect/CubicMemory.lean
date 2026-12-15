import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.CubicMemory

theorem quartic_shift (r e p : ℝ) :
    ((3/2)*r^4-r^4)/4+e*p*r = r^4/8+e*p*r := by ring

theorem phase_square (d r : ℝ) (h : d^2 = 2*r^2) :
    d^2/2 = r^2 ∧ -d^2/2 = -r^2 := by
  constructor <;> linarith

theorem coefficient_cancel (r p a : ℝ) :
    (a + (1+2*r^2-(-r^2))*(35/18)*p^2)/32 -
    (a + (1+2*r^2-r^2)*(35/18)*p^2)/32 =
    (1/16)*r^2*p^2*(35/18) := by ring

theorem coefficient_lower (r p : ℝ) (hr : 117/1000 < r) (hp : 17/100 < p) :
    48/1000000 < (1/16)*r^2*p^2*(35/18) := by
  have u : (117/1000 : ℝ)^2 < r^2 := by nlinarith [sq_nonneg (r-117/1000)]
  have v : (17/100 : ℝ)^2 < p^2 := by nlinarith [sq_nonneg (p-17/100)]
  have w := mul_pos (sub_pos.mpr u) (sub_pos.mpr v)
  nlinarith

theorem window_gap (t a x y : ℝ)
    (lo : 1/20000000 ≤ t) (hi : t ≤ 1/10000000)
    (ha : 48/1000000 < a)
    (hx : -120*t^3 ≤ x) (hy : y ≤ 120*t^3) :
    6/100000000000000000000 < a*t^2+x-y := by
  have u : (1/20000000 : ℝ)^2 ≤ t^2 := by nlinarith [sq_nonneg (t-1/20000000)]
  have v : 0 < t^2 := by linarith
  have w := mul_pos (sub_pos.mpr ha) v
  have m := mul_nonneg (sub_nonneg.mpr hi) (sq_nonneg t)
  nlinarith

theorem deterministic_gap (x y z : ℝ)
    (h : 6/100000000000000000000 < x-y) :
    3/100000000000000000000 < x-z ∨ 3/100000000000000000000 < z-y := by
  by_cases hz : 3/100000000000000000000 < x-z
  · exact Or.inl hz
  · exact Or.inr (by linarith)

end Tect.CubicMemory

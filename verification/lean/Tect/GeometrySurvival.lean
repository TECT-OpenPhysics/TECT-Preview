import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.GeometrySurvival

theorem split_exit (d a b c : ℝ) (h : d ≥ a+b) (ha : a ≥ 0)
    (hb : b ≥ 0) (hc : c ≤ a ∨ c ≤ b) : c ≤ d := by
  rcases hc with h1 | h2 <;> linarith

theorem trap_budget (p x y u v a b : ℝ)
    (h : y-x ≥ a) (k : u ≥ y) (m : p-u = b) (n : v ≤ x) :
    p-v ≥ a+b := by linarith

theorem diagonal_box (y z b : ℝ)
    (h : y ≥ -1) (k : z ≥ -1) (m : b = 1+(y+z)/2)
    (n : b ≤ 3/10) : y ≤ -2/5 ∧ z ≤ -2/5 := by
  constructor <;> linarith

theorem tangent_cap (r s : ℝ) : r*s-s^2/2 ≤ r^2/2 := by
  nlinarith [sq_nonneg (r-s)]

theorem optimizer_shift (x y r : ℝ)
    (h : (x-y)^2 ≤ r*(x-y)) : (x-y)^2 ≤ r^2 := by
  nlinarith [sq_nonneg (r-(x-y))]

theorem switch_unique (a b c d : ℝ)
    (h : a = b) (ha : c < a) (hb : b < d) : c < d := by linarith

theorem survival_interval (s e : ℝ) (hs : 18.16 < s) (ht : s < 18.18)
    (he : 218.698 < e) (hf : e < 218.702) :
    200.518 < e-s ∧ e-s < 200.542 := by constructor <;> linarith

end Tect.GeometrySurvival

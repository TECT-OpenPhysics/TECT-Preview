import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.CellFringe

theorem dropped_diagonal (a b : ℝ) :
    ((a+b)/2)^2 ≤ (a^2+b^2)/2 := by nlinarith [sq_nonneg (a-b)]

theorem lost_variance (a b : ℝ) :
    (a^2+b^2)/2 - ((a+b)/2)^2 = (a-b)^2/4 := by ring

theorem kernel_inside (x y : ℝ) (h : x ≤ y) (hy : y ≤ 3) :
    (1-x^2/9)-(1-y^2/9) ≤ (2/3)*(y-x) := by
  nlinarith [mul_nonneg (sub_nonneg.mpr h) (show 0 ≤ 6-x-y by linarith)]

theorem two_costs (u f t a : ℝ) (h : u ≤ t+a) (g : t ≤ f+a) :
    u-f ≤ 2*a := by linarith

theorem opposite_labels (e : ℝ) (h : 3*e ≤ 1) (g : 2 ≤ e+2*e) :
    False := by linarith

theorem strip_cap (s g : ℝ) (h : s ≤ g^2+1) :
    2*s+2*g^2 ≤ 4*g^2+2 := by linarith

theorem noise_margin (z a b : ℝ) (h : a ≤ z/4) (g : b ≤ z/2) :
    a+b ≤ 3*z/4 := by linarith

theorem three_parts (a b c d : ℝ) (ha : a ≤ d^2/3) (hb : b ≤ d^2/3)
    (hc : c ≤ d^2/3) : a+b+c ≤ d^2 := by linarith

theorem leakage_budget (d : ℝ) :
    d-2*(d/8)-4*(d/16) = d/2 := by ring

end Tect.CellFringe

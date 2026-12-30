import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

namespace Tect.ReadSkew

theorem shift_weight (x y : ℝ) (hy : y^2 ≤ 9) :
    1 + (x+y)^2 ≤ 20*(1+x^2) := by nlinarith [sq_nonneg (x-y)]

theorem projected_reservoir (p b h : ℝ) (hp : p ≤ b+h) (hh : h ≤ 6*b) :
    p ≤ 7*b := by linarith

theorem derivative_cost (p q a b r s : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hp : p ≤ 20*r) (hq : q ≤ 7*s) :
    p*a + 2*q*b ≤ 20*r*a + 14*s*b := by
  nlinarith [mul_le_mul_of_nonneg_right hp ha, mul_le_mul_of_nonneg_right hq hb]

theorem independent_clocks (x y r : ℝ) (hx : x ≤ r/2) (hy : y ≤ r/2) :
    x+y ≤ r := by linarith

theorem clock_loss (L x y r d : ℝ) (hl : 0 ≤ L)
    (h : x+y ≤ r) (hr : 72*L*r ≤ d) : L*x + L*y ≤ d/72 := by
  linarith [mul_le_mul_of_nonneg_left h hl]

theorem actual_gap (a b x y d : ℝ) (h : 32*(a-b) ≥ 25*d)
    (hc : (a-x)+(y-b) ≤ d/72) : x-y ≥ 221*d/288 := by linarith

theorem noisy_gap (a b x y d : ℝ) (h : a-b ≥ 221*d/288)
    (hx : a-x ≤ d/1152) (hy : y-b ≤ d/1152) : x-y ≥ 49*d/64 := by linarith

theorem actual_interval (x y e d : ℝ) (h : x-y ≥ 49*d/64)
    (he : e ≤ d/1152) : x-y-2*e ≥ 55*d/72 := by linarith

theorem nominal_interval (g e d : ℝ) (h : g-2*e ≥ 55*d/72) :
    g-(2*e+d/72) ≥ 3*d/4 := by linarith

theorem enclosure (x a b g r s : ℝ) (hx : x = a+b)
    (ha : -r ≤ a-g ∧ a-g ≤ r) (hb : -s ≤ b ∧ b ≤ s) :
    g-(r+s) ≤ x ∧ x ≤ g+(r+s) := by
  constructor <;> linarith [ha.1, ha.2, hb.1, hb.2]

theorem separated (g e d : ℝ) (hd : 0 < d) (h : g-2*e ≥ 55*d/72) :
    0 < g-(2*e+d/72) := by linarith

end Tect.ReadSkew

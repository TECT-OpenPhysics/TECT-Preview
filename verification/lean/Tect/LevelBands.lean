import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.LevelBands

theorem preserved_offset (f q l b a : ℝ) (h : q = b + a / 2) :
    f + l*q - l*b = f + l*a/2 := by rw [h]; ring

theorem mean_budget (s h z : ℝ) (hh : h ≤ z) :
    3*z/4 + 3*h*(s+1/12) ≤ z+3*h*s := by linarith

theorem distance_slack (r d : ℝ) (hr : 0 ≤ r) (hd : 0 < d)
    (hb : 16*r^2 ≤ 7*d^2) : 3*r < 2*d := by
  by_contra! hn
  nlinarith [mul_self_le_mul_self (by linarith : 0 ≤ 2*d) hn]

theorem effective_radius (r a b d : ℝ) (hr : 3*r ≤ 2*d)
    (ha : 96*a ≤ d) (hb : 96*b ≤ d) : 16*(r+a+b) ≤ 11*d := by linarith

theorem root_cost (x : ℝ) (h : 16*x^2 ≤ 11) : x < 5/6 := by nlinarith

theorem density_margin (x : ℝ) (h : x ≤ 5/6) :
    65/64*x < 7/8 := by linarith

theorem tail_margin (x : ℝ) (h : x ≤ 5/6) :
    65/64*(1+x) < 15/8 := by linarith

theorem balance (d a i l : ℝ) (ha : 32*a ≥ 25*d)
    (hi : 32*i ≤ d) (hl : 64*l ≤ 15*d) :
    64*(a-i-l) ≥ 33*d := by linarith

theorem charge_variation (x y r : ℝ) :
    x^2 + (1+y)^2*r^2 - r^2 = x^2 + (2*y+y^2)*r^2 := by ring

theorem level_jacobian (e p r m : ℝ) :
    (-e*p)*(2*r^2)-(r^2+m)*0 = -2*e*p*r^2 := by ring

end Tect.LevelBands

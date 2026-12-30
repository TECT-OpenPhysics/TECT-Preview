import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.NoisyRecord

theorem trace_loss (a b p t : ℝ) (ha : a-p ≤ 2*t) (hb : p-b ≤ 2*t) :
    a-b ≤ 4*t := by linarith

theorem fringe_cost (e t : ℝ) (ht : 8*t ≤ e) (hp : 0 ≤ t) :
    e+5*t ≤ 2*e := by linarith

theorem phase_gain (x : ℝ) (lo : 0 ≤ x) (hi : 24*x ≤ 1) :
    4*x^2 ≤ x/4 := by nlinarith [mul_nonneg lo (sub_nonneg.mpr hi)]

theorem weighted_gain (x : ℝ) (lo : 0 ≤ x) (hi : 24*x ≤ 1) :
    6*x^2 ≤ x/4 := by nlinarith [mul_nonneg lo (sub_nonneg.mpr hi)]

theorem three_errors (a b c d : ℝ) (h : a ≤ d^2/48)
    (i : b ≤ d^2/3) (j : c ≤ d^2/12) :
    a+b+c ≤ 7*d^2/16 := by linarith

theorem density (d : ℝ) : d-2*(7/8)*d/8 = 25*d/32 := by ring

theorem signed_flux (d : ℝ) :
    25*d/32-2*(d/64)-4*(1+7/8)*d/32 = 33*d/64 := by ring

theorem transport_slack (d : ℝ) (h : 0 < d) : d/2 < 33*d/64 := by linarith

theorem charge_repair (q s j a : ℝ)
    (h : a^2*q = q-(s^2+j^2)/2) :
    a^2*q+s^2/2+j^2/2 = q := by linarith

theorem axial_fourth (x y : ℝ) :
    ((x+y)^4+(x-y)^4)/2 = x^4+6*x^2*y^2+y^4 := by ring

end Tect.NoisyRecord

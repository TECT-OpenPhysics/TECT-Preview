import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.PastGap

theorem drift (s d a b h : ℝ) :
    s - h*d + a*h^2 + b*h^3 - s + h*d - a*h^2 = b*h^3 := by ring

theorem backward (e i j h : ℝ) :
    -2*e*(i*(-h)^2/2+j*(-h)^3/3) =
      -e*i*h^2 + 2*e*j*h^3/3 := by ring

theorem transverse (e p m x : ℝ) (mask : x^2 = x) :
    (8*e^2*x^2*p*m+8*e^2*x*p*m)/2 = 8*e^2*x*p*m := by
  rw [mask]
  ring

theorem sign_margin (a b c r : ℝ) (hr : 0 < r)
    (ha : a ≥ 4*r) (hb : b ≥ -2*r) (hc : c ≥ -r) : 0 < a+b+c := by
  linarith

theorem time_window (z : ℝ) (l : 1/2 ≤ z) (u : z ≤ 1) :
    4*z^2+1 ≤ 5*z := by
  nlinarith [mul_nonneg (sub_nonneg.mpr l) (sub_nonneg.mpr u)]

theorem large_branch (x risk : ℝ) (hx : x ≤ 5/3)
    (h : x+3/8 ≤ 2*risk) : x-3/4+5/48 ≤ risk := by linarith

theorem small_branch (x risk : ℝ) (hx : 3/8 ≤ x)
    (h : 1/2 ≤ risk) : 3/4-x+5/48 ≤ risk := by linarith

theorem same_observation (x y p r : ℝ)
    (h : x-p ≤ r) (k : p-y ≤ r) : x-y ≤ 2*r := by linarith

end Tect.PastGap

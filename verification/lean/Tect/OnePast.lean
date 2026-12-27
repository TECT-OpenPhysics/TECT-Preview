import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.OnePast

theorem two_points (x y a b : ℝ) (hx : x - a ≤ b) (hy : a - y ≤ b) :
    x - y ≤ 2*b := by linarith

theorem lower_branch (s t b r e z : ℝ) (hs : s*t ≥ b) (hr : r ≥ -e) (hz : z ≤ 0) :
    b - e ≤ s*t + r - z := by linarith

theorem innovation (s C T u v : ℝ) :
    C*T^2 - (-s*T + C*T^2 + u + v) = s*T - (u+v) := by ring

theorem one_read (s C t T r w e z : ℝ) (hz : z*T=t) :
    s*t + C*t^2 + r - (C*t^2 + z*(C*T^2-(-s*T + C*T^2+w+e))) =
      r+z*(w+e) := by
  subst t
  ring

theorem raw_read (s C t T r w e z : ℝ) (hz : z*T=t) :
    s*t + C*t^2 + r + z*(-s*T + C*T^2+w+e) =
      C*t*(t+T)+r+z*(w+e) := by
  subst t
  ring

theorem midpoint (s l u : ℝ) (hl : l ≤ s) (hu : s ≤ u) :
    -(u-l)/2 ≤ s-(l+u)/2 ∧ s-(l+u)/2 ≤ (u-l)/2 := by
  constructor <;> linarith

theorem same_lag_gain (x : ℝ) (lo : 1 ≤ x) (hi : x ≤ 5/4) :
    137*x - 64/5*x^2 ≥ 621/5 := by
  nlinarith [mul_nonneg (sub_nonneg.mpr lo) (sub_nonneg.mpr hi)]

theorem noise_shift (a b e : ℝ) : (a+e)-(b+e) = a-b := by ring

end Tect.OnePast

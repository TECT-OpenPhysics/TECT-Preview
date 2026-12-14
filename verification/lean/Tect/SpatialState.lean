import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Linarith

namespace Tect.SpatialState

theorem locked_block (d e a r : ℝ) :
    (d+4*e*r)*a - 2*e*a*(2*r) = d*a := by ring

theorem locked_reservoir (e a r g : ℝ) (h : g*r=e*a^2) :
    -2*e*a*a+g*(2*r) = 0 := by nlinarith

theorem restore_simple (k c : ℝ) (hk : 0 < k) (hc : 0 < c) :
    0 < k*c := mul_pos hk hc

theorem variance_sign (p d a : ℝ) (hp : 0 < p) (hd : d < 0) (ha : 0 < a) :
    2*p^2*a*d < 0 :=
  mul_neg_of_pos_of_neg (mul_pos (mul_pos (by norm_num) (pow_pos hp 2)) ha) hd

theorem common_boost (r s j k t : ℝ) :
    ((j+r*t)+(k+2*s*t))/2 = (j+k)/2+(r/2+s)*t := by ring

theorem phase_rigid (r s t : ℝ) (hr : 0 < r) (hs : 0 ≤ s)
    (h : (r/2+s)*t = 0) : t = 0 :=
  (mul_eq_zero.mp h).resolve_left (ne_of_gt (by linarith))

end Tect.SpatialState

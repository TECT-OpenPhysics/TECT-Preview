import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.SpatialStability

theorem pauli_real (x y : ℝ) :
    (2*x*y)^2+(x^2-y^2)^2=(x^2+y^2)^2 := by ring

theorem class_weight (q : ℝ) (hq : 0 ≤ q) (hu : q ≤ 1) :
    18+15*q+9.375*q^2 ≤ (42.375 : ℝ) := by
  nlinarith [mul_nonneg hq (sub_nonneg.mpr hu)]

theorem pole_expansion (A B C c t : ℝ) :
    A*(1+2*c*t+t^2)^2 + B*t^2*(1+2*c*t+t^2)+C =
    (A+C)+4*c*A*t+((2+4*c^2)*A+B)*t^2+
      2*c*(2*A+B)*t^3+(A+B)*t^4 := by ring

theorem coefficient_order (A B c : ℝ) (ha : A < 0) (hc : 0 < c)
    (h : 0 ≤ (2+4*c^2)*A+B) : 0 < 2*A+B := by
  have h1 : 0 < c^2*(-A) := mul_pos (pow_pos hc 2) (neg_pos.mpr ha)
  linarith

theorem separated_orbits (p w : ℝ) (hw : 0 ≤ w) :
    2*p ≤ p+p+w := by linarith

theorem opposite_parity (inner : ℝ) (h : inner = -inner) :
    inner = 0 := by linarith

theorem no_common_modulus (p upper : ℝ) (hp : 17/100 < p)
    (h : 2*p ≤ upper) : 34/100 < upper := by linarith

end Tect.SpatialStability

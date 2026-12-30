import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

namespace Tect.CellReadback

theorem scale_budget (z u d : ℝ) (a : 81*z ≤ u) (b : 8*u ≤ d) :
    648*z ≤ d := by linarith

theorem conserved_mass (z q : ℝ) (hz : 81*z ≤ 1)
    (hq : q ≤ 43/432 + 9*z/8) : q < 1/8 := by linarith

theorem weighted_noise (a b z : ℝ) (ha : 4*a ≤ z) (hb : 4*b ≤ z) :
    a/2 + b ≤ 3*z/8 := by linarith

theorem center_cost (h q z : ℝ) (hh : 0 ≤ h) (hq : q ≤ 1/8) (hz : h ≤ z) :
    3*h*q/2 ≤ 3*z/16 := by nlinarith [mul_le_mul_of_nonneg_left hq hh]

theorem single_error (x y z d : ℝ) (hx : x ≤ 3*z/16)
    (hy : y ≤ 3*z/8) (hz : 648*z ≤ d) :
    x+y ≤ d/1152 := by linarith

theorem read_gap (a b x y d : ℝ) (gap : 32*(a-b) ≥ 25*d)
    (hx : a-x ≤ d/1152) (hy : y-b ≤ d/1152) :
    x-y ≥ 449*d/576 := by linarith

theorem interval_gap (x y d e : ℝ) (gap : 576*(x-y) ≥ 449*d)
    (he : e ≤ d/1152) : (x-e)-(y+e) ≥ 7*d/9 := by linarith

theorem no_overlap (x y d e t : ℝ) (hd : 0 < d)
    (gap : (x-e)-(y+e) ≥ 7*d/9) (ht : x-e ≤ t) : y+e < t := by linarith

theorem nonzero_margin (d : ℝ) (hd : 0 < d) : 3*d/4 < 7*d/9 := by linarith

end Tect.CellReadback

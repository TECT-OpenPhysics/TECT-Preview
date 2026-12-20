import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.MomentOrder

theorem translated_fifth (r h : ℝ) :
    r^5 - 5*(r+h)^5 + 10*(r+2*h)^5 - 10*(r+3*h)^5 +
      5*(r+4*h)^5 - (r+5*h)^5 = -120*h^5 := by
  ring

theorem acceleration (b e p c : ℝ) :
    -(1+b^2)*(b+b^3-e*p)+2*e*c =
    -b^5 - 2*b^3 - b + e*p*(1+b^2) + 2*e*c := by
  ring

theorem restriction (w i a t : ℝ) (hi : i > t*w) :
    a*w-i < (a-t)*w := by
  linarith

theorem small_interval (q : ℝ) (h : q ≤ q^2) (h0 : 0 ≤ q)
    (h1 : q < 1) : q = 0 := by
  by_contra hn
  have hq : 0 < q := lt_of_le_of_ne h0 (Ne.symm hn)
  nlinarith [mul_pos hq (sub_pos.mpr h1)]

theorem fixed_gap (g x y z : ℝ) (hg : 0 < g) (hx : x < g/4)
    (hy : y < g/4) (h : g ≤ x+y+z) : 2*(g/8) < z := by
  linarith

end Tect.MomentOrder

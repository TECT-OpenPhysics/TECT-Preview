import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Linarith

namespace Tect.PhaseMemory

theorem cubic_phase (a b d : ℝ) (h : a^2 = 2*b^2/3) :
    (3/2)*a^3*d = a*b^2*d := by
  linear_combination (3/2*a*d)*h

theorem quartic_fixed (a b : ℝ) (h : a^2 = 2*b^2/3) :
    (45/8)*a^4 = (5/2)*b^4 := by
  linear_combination (45/8)*(a^2+2*b^2/3)*h

theorem center_shift (a b m n k : ℝ) :
    (a+k-(m+k))*(b+k-(n+k))=(a-m)*(b-n) := by ring

theorem endpoint_square (u r s : ℝ) :
    (u+r)*(u+s) = (u^2-r^2-s^2+(u+r+s)^2)/2 := by ring

theorem signed_gap (q a b d e : ℝ) (hq : 2*q ≥ a-b-d)
    (ha : a ≥ 2*e^2) (hb : b ≤ (108/110*e)^2)
    (hd : d ≤ (108/110*e)^2) :
    q ≥ (1-(108/110)^2)*e^2 := by linarith

theorem scaled_margin (t x : ℝ) (ht : 1/10000 ≤ t)
    (hx : x ≥ ((110/1000000)^2-(108/1000000)^2)*t^2) :
    x ≥ 436/10^20 := by nlinarith

theorem amplified (a b s d : ℝ) :
    (a+d*s)*(b+d*s) - a*b = d*s*(a+b)+d^2*s^2 := by ring

end Tect.PhaseMemory

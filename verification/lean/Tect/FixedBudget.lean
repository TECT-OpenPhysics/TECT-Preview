import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.FixedBudget

theorem charge_level (a s b : ℝ) (h : a + s/2 = 0) :
    -b + s/2 = -(b + a) := by linarith

theorem lower_symbol (x : ℝ) :
    (1+x)^2/2-1 ≤ x^2 := by nlinarith [sq_nonneg (x-1)]

theorem drift_remainder (h d : ℝ) :
    h^4+h*(d*h)^4+h^2*(d*h)^2+h^3*(d*h) =
    h^4*(1+d^4*h+d^2+d) := by ring

theorem normalized_envelope (b c d : ℝ) (hb : b ≤ 1)
    (hc : c ≤ 1) (hd : d ≤ 1) : 1+b+c+d ≤ 4 := by linarith

theorem ratio_bound (u v : ℝ) (hu : 0 ≤ u) (hv : v ≤ 4) :
    u*v ≤ 4*u := by nlinarith

theorem budget (m r n : ℝ) (hm : 0 < m) (hr : r ≤ m/2)
    (hn : n ≤ m/4) : r+n < m := by linarith

theorem centered (x y z : ℝ) :
    x-z = (x-y)+(y-z) := by ring

theorem window_gain (g t T : ℝ) (hp : 0 ≤ g) (ht : T/2 ≤ t) :
    g*T/2 ≤ g*t := by nlinarith

end Tect.FixedBudget

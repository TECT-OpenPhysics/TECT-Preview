import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.PhaseTriads

theorem neutral (u x y : ℝ) :
    (2*u+x) + (2*u+y) - (2*u+x+y) - 2*u = 0 := by ring

theorem reciprocal_factor (t : ℝ) :
    1-(1-3*t)*(1+t)^3 = 6*t^2+8*t^3+3*t^4 := by ring

theorem real_loss (t : ℝ) : 1-4*t ≤ (1-t)*(1-3*t) := by
  nlinarith [sq_nonneg t]

theorem chord_bound (t c : ℝ) (ht : 0 ≤ t) (hc : 1-4*t ≤ c) :
    2*(1-c) ≤ 9*t := by linarith

theorem parseval_budget (m t visible tail : ℝ)
    (hv : visible ≤ 16^2*m*t) (hh : tail ≤ m*t) :
    visible + tail ≤ 257*m*t := by linarith

theorem noisy_cover (t truth reading : ℝ) (h : truth ≤ t/4)
    (hn : reading ≤ truth+t/4) : reading ≤ t/2 := by linarith

theorem disjoint (t x : ℝ) (ht : t ≤ 1/4)
    (hp : 1-x ≤ t/2) (hm : x+1 ≤ t/2) : False := by linarith

theorem margin (d y a b : ℝ) (hy : d ≤ y)
    (ha : -d/8 ≤ a) (hb : b ≤ d/8) : 3*d/4 ≤ y+a-b := by linarith

end Tect.PhaseTriads

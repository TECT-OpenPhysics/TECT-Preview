import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.OneFringe

theorem modulus_gap (a f : ℝ) : (a^2-f^2)^2 - (a-f)^4 =
    4*a*f*(a-f)^2 := by ring

theorem phase_cost (m h : ℝ) (hm : 0 ≤ m-h) (hh : 0 ≤ h) :
    m*(2*(m-h)) ≤ 2*(m^2-h^2) := by
  nlinarith [mul_nonneg hm hh]

theorem complex_square (x y f : ℝ) :
    (x^2-y^2-f^2)^2+(2*x*y)^2 =
    (x^2+y^2-f^2)^2 + 4*f^2*y^2 := by ring

theorem real_cross (x y s : ℝ) :
    x^2+(y-s)^2 = x^2+y^2+s^2-2*s*y := by ring

theorem opposite_score (a c p : ℝ) :
    p*c^2*(3+a^2)/2 - p*c^2*(1-a^2)/2 = p*c^2*(1+a^2) := by ring

theorem node_strip (x y b : ℝ) :
    x^2+(y-b)^2 ≤ 2*(x^2+y^2)+2*b^2 := by
  nlinarith [sq_nonneg (y+b), sq_nonneg x]

theorem noisy_cover (x n t : ℝ) (hx : x ≤ t/4) (hn : n ≤ t/4) :
    x+n ≤ t/2 := by linarith

theorem split_budget (a b c d : ℝ)
    (ha : a ≤ d^2/3) (hb : b ≤ d^2/3) (hc : c ≤ d^2/3) :
    a+b+c ≤ d^2 := by linarith

theorem transport (gap err d : ℝ)
    (hg : 3*d/4 ≤ gap) (he : err ≤ d/4) : d/2 ≤ gap-err := by linarith

end Tect.OneFringe

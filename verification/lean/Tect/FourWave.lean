import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.FourWave

theorem fourth (a x y : ℝ) :
    4*(45/8+9*a^2/2+3*a^4/8+3*a*x*y) =
    (5/2)*(3+a^2)^2+3*a^2-a^4+12*a*x*y := by ring

theorem paired_phase (a x y : ℝ) :
    (-x)*(-y)=x*y ∧ -x+a*(-y)=-(x+a*y) := by
  constructor <;> ring

theorem ideal_product (s r t : ℝ) :
    (s+r)*(s+t)=(s+(r+t)/2)^2-((r-t)/2)^2 := by ring

theorem signed_product (s r t : ℝ) :
    2*(s+r)*(s+t)=s^2-r^2-t^2+(s+r+t)^2 := by ring

theorem signed_rate (q a b d : ℝ) (hq : 2*q ≥ a-b-d)
    (ha : a ≥ (225:ℝ)^2) (hb : b ≤ (108:ℝ)^2)
    (hd : d ≤ (108:ℝ)^2) : q ≥ 27297/2 := by linarith

theorem aligned_error (x y r : ℝ) :
    (x+r)*(y+r)-2*x*y=2*r^2-(x-r)*(y-r) := by ring

theorem early_excess (x y : ℝ) (h : x*y ≤ (1364/1000:ℝ)^2) :
    2-x*y ≥ 8719/62500 := by linarith

theorem late_margin (d : ℝ) (h : d ≤ 250/3) (hn : 0 ≤ d) :
    225*(225-2*8) - 2*d*(230+8) - d^2 > 0 := by
  nlinarith [mul_nonneg hn (sub_nonneg.mpr h)]

end Tect.FourWave

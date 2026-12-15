import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.CarrierBand

theorem boxes (K j : ℕ) (lo : K < j) (hi : j ≤ 2*K) :
    2*K < 2*j ∧ 2*K < 3*j ∧ j ≤ 2*K := by omega

theorem family_step (k : ℝ) :
    3*k*(k+1)/2 + (2*k+2) + (2*k+3) - (k+2) = 3*(k+1)*(k+2)/2 := by ring

theorem fourth_shift (a d : ℝ) :
    (a^4+6*a^2*d^2+3*d^4/2-(a^2+d^2)^2)/4 = a^2*d^2+d^4/8 := by ring

theorem cubic (a b d f x : ℝ) :
    (a+d*x)^2*(b+f*x) =
      a^2*b+(2*a*b*d+a^2*f)*x+(b*d^2+2*a*d*f)*x^2+d^2*f*x^3 := by ring

theorem folded (a b d f : ℝ) :
    a^2*b+(b*d^2+2*a*d*f)/2 = (a*b+d*f)*a+d^2*b/2 ∧
    2*a*b*d+a^2*f+d^2*f*3/4 = (2*a*b+3*d*f/4)*d+a^2*f := by
  constructor <;> ring

theorem dispersion_floor (k Z : ℝ) :
    k*(k+Z)/2 - (k^2/4-Z^2/4) = (k+Z)^2/4 := by ring

theorem real_margin (v t : ℝ) (hv : 119/10000-26*t ≤ v) (ht : t ≤ 1/5000) :
    6/1000 < v := by linarith

theorem threshold (v noise : ℝ) (hv : 6/1000 < v)
    (a : -(1/400) ≤ noise) (b : noise ≤ 1/400) :
    noise < 3/1000 ∧ 3/1000 < v+noise := by constructor <;> linarith

theorem budget (n L e : ℝ) (h : (2*e)^2*(n-1) < 18*L) :
    2*e^2*(n-1)/9 < L := by linarith

end Tect.CarrierBand

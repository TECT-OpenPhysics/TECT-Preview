import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.RobustSixth

theorem repair_variance (r a s h : ℝ)
    (ha : a^2*r^2 = r^2 - (s^2+h^2)/2) :
    a^2*r^2 + s^2/2 + h^2/2 = r^2 := by linarith

theorem fourth_average (x h : ℝ) :
    x^4 + 6*x^2*h^2*(1/2) + h^4*((3/8+3/8+6*(1/2)^2)/4)
    = x^4 + 3*h^2*x^2 + (9/16)*h^4 := by ring

theorem density_polarization (u v b c : ℝ) :
    (u^2/2+b^2)-(v^2/2+c^2) =
    (u+v)*(u-v)/2+(b+c)*(b-c) := by ring

theorem two_errors (d y x a b : ℝ) (hy : d ≤ y)
    (h : x = y + a - b) (ha : -d/8 ≤ a) (hb : b ≤ d/8) :
    3*d/4 ≤ x := by linarith

theorem four_defects (d x f a b c e : ℝ)
    (hx : 3*d/4 ≤ x) (h : x = f - a - b + c + e)
    (ha : -d/16 ≤ a) (hb : -d/16 ≤ b)
    (hc : c ≤ d/16) (he : e ≤ d/16) : d/2 ≤ f := by linarith

theorem translated_pair (x y a b : ℝ) (h : x = y) (h0 : a = b) :
    (x-a)-(y-b) = 0 := by linarith

end Tect.RobustSixth

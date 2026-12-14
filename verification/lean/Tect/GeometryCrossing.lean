import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.GeometryCrossing

theorem flux_difference (f df g dg : ℝ) :
    (f+df)*(g+dg)-f*g = df*(g+dg)+f*dg := by ring

theorem pressure_remainder (s p d y q x : ℝ) :
    (p+s*d)*(q+s*x)-p*q-s*(p*x+y*q) =
      s*((d-y)*q+s*d*x) := by ring

theorem second_rate (x dx y dy : ℝ) :
    (x+dx)*(y+dy)-x*y = dx*y+(x+dx)*dy := by ring

theorem cross_terms (x y z : ℝ) :
    (x+y+z)^2-(x+z)^2 = 2*x*y+2*y*z+y^2 := by ring

theorem apex_quartic (a b h : ℝ) :
    a*(1-h)^2+b*(1-h)-(a+b) = -(2*a+b)*h+a*h^2 := by ring

theorem guard_opposite (s u v : ℝ) (hs : s=0) (hu : u<0) (hv : v>0) :
    0 < s-u ∧ s-v < 0 := by constructor <;> linarith

theorem first_order_growth (R D d : ℝ) (h : D>0) (g : R>0)
    (h1 : D*d = R) : d>0 := by
  apply lt_of_not_ge
  intro H
  have k := mul_nonpos_of_nonneg_of_nonpos (le_of_lt h) H
  linarith

end Tect.GeometryCrossing

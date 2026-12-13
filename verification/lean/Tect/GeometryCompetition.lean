import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryCompetition

theorem charged_square (a x y u v t : ℝ) :
    (a+t*x+t^2*u)^2+(t*y+t^2*v)^2 =
      a^2+2*a*x*t+(x^2+y^2+2*a*u)*t^2+
      2*(x*u+y*v)*t^3+(u^2+v^2)*t^4 := by ring

theorem derivative_metric (j k a b c dj dk : ℝ) :
    a*(dj*j+j*dj)+2*b*(dj*k+j*dk)+c*(dk*k+k*dk) =
    2*((a*j+b*k)*dj+(b*j+c*k)*dk) := by ring

theorem step_subtraction (q z e : ℝ) :
    (q+z)-(q+(e-2*z)/2)=(4*z-e)/2 := by ring

theorem matched_amplitude (a c t : ℝ) :
    2*(t-a*c*t^2)+4*a*c*t^2=2*t+2*a*c*t^2 := by ring

theorem tetrahedral_cubic (a b c d : ℝ) :
    a^3+b^3+c^3+d^3 -
      (a+b+c+d)*(a^2+b^2+c^2+d^2-a*b-a*c-a*d-b*c-b*d-c*d) =
    3*(a*b*c+a*b*d+a*c*d+b*c*d) := by ring

theorem three_equal (a : ℝ) :
    (2*((3*a)^3+3*(-a)^3))^2*3 =
    4*((3*a)^2+3*(-a)^2)^3 := by ring

theorem angular_norm (u c : ℝ) :
    u-2*c*c+c^2=u-c^2 := by ring

theorem real_row (a b : ℝ) :
    2*a*(3*b-b)-8*a*b = -4*a*b := by ring

theorem imaginary_row (a b : ℝ) :
    2*a*(3*b+b)-8*a*b = 0 := by ring

end Tect.GeometryCompetition

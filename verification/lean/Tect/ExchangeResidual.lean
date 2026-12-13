import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.ExchangeResidual

theorem real_hessian (a b c x y : ℝ) :
    x*(-a*y+b*x)+y*(-b*y+c*x) =
    ((a-c)*(-2*x*y)+2*b*(x^2-y^2))/2 := by ring

theorem exchange_mixed (s t p q : ℝ) :
    (t*p-s*q)+(q*s-p*t) = 0 := by ring

theorem midpoint_cubic (x y : ℝ) :
    (x+y/2)^3-(x-y/2)^3 = (3*x^2+y^2/4)*y := by ring

theorem radial_phase (a b c g : ℝ) :
    a^2-g*a+b^2-g*b-(c^2-g*c) = a^2-g*a-(c-b)*(c+b-g) := by ring

theorem parallel_planes (a b c : ℝ) :
    b*(c+a-b)^2-a*(c+b-a)^2 = (b-a)*((c-a-b)^2-4*a*b) := by ring

theorem translated_cost (r : ℝ) :
    r + (7/2)*(4/7) - 4*((2+r)/4) = 0 := by ring

theorem radius_gain : (5/24 : ℝ)-1/4 = -1/24 := by ring

theorem primitive_gain : (12/7 : ℝ)+2-15/4 = -1/28 := by ring

theorem contraction_gap (t : ℝ) :
    1-(t+(1-t)/4+(1-t)/4) = (1-t)/2 := by ring

end Tect.ExchangeResidual

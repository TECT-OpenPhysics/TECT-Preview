import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryGrowth

theorem stationarity (a l g s e r : ℝ) :
    (1+r^2-2*(a+l*(s-2*r^2)+g*(s-2*r^2)^2-2*e*r))*r-e*(s-2*r^2) =
    (1-2*(a+l*s+g*s^2))*r+6*e*r^2+(1+4*l+8*g*s)*r^3-8*g*r^5-e*s := by ring

theorem conversion (a b x y z w : ℝ) :
    (b+z)*((a+x)^2-y^2)+2*w*(a+x)*y =
    b*a^2+2*b*a*x+z*a^2+b*(x^2-y^2)+2*a*(x*z+y*w)+z*(x^2-y^2)+2*w*x*y := by ring

theorem pauli (a b x y : ℝ) :
    (a*y+b*x)^2+(a*x-b*y)^2 = (a^2+b^2)*(x^2+y^2) := by ring

theorem phase_null (a e r : ℝ) :
    4*e*r*a-2*e*a*(2*r) = 0 := by ring

theorem centered (a b c s t : ℝ) :
    a*s^2+2*b*s*(s-t)+c*(s-t)^2 =
    (a+2*b+c)*s^2-2*(b+c)*s*t+c*t^2 := by ring

theorem real_resolvent (d h x y : ℝ) :
    (h*x-d*y)^2+(h*y+d*x)^2=(h^2+d^2)*(x^2+y^2) := by ring

theorem soft_phase (a b e r s : ℝ) :
    (4*e*r*a^2 - 4*e*s*a*b)*r + e*s^2*b^2 =
    e*(2*r*a-s*b)^2 := by ring

theorem rate_order :
    (200 : ℝ)/1000000 - 195/1000000 = 1/200000 := by ring

end Tect.GeometryGrowth

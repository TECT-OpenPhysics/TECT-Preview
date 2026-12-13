import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryOrder

theorem reduced_stationarity (a c e s w : ℝ) :
    2*a*w+(1+16*c*s)*w^3-48*c*w^5+6*e*w^2-e*s =
    2*a*w+w^3-e*(s-2*w^2)-4*w*(c*(-2*w^2)*(2*s-6*w^2)-e*w) := by ring

theorem tangent (c t e w a p r : ℝ) :
    c*p*(p-t-2*w^2)^2+a*r^2+r^4/4-e*p*r -
    (c*t*(-2*w^2)^2+a*w^2+w^4/4-e*t*w) -
    (c*(-2*w^2)*(2*t-2*w^2)-e*w)*(p+2*r^2-t-2*w^2) =
    c*(p-4*w^2)*(p-t)^2-e*(p-t)*(r-w) +
    (a-2*(c*(-2*w^2)*(2*t-2*w^2)-e*w)+(r^2+2*r*w+3*w^2)/4)*(r-w)^2 +
    (2*a*w+w^3-e*t-4*w*(c*(-2*w^2)*(2*t-2*w^2)-e*w))*(r-w) := by ring

theorem mean_budget (z b : ℝ) :
    (z-1)^2*(z-b) = z*(z-1-b/2)^2+(b-b^2/4)*z-b := by ring

theorem spectral_difference (n h Y Z : ℝ) :
    Y*(n*h)^2+Z*n*h-(Y*(3*h)^2+Z*3*h) =
    (n-3)*h*((n+3)*Y*h+Z) := by ring

theorem curvature (y : ℝ) :
    45/2*y^2-96/5*y+41/10 = 45/2*(y-32/75)^2+1/250 := by ring

theorem angular_cubic (t : ℝ) :
    t^2-9*t/8+3/8-(1-t)^3/4 =
    (t-1/2)^2*(t+1)/4 + (t-3/8)^2/4+7/256 := by ring

theorem shell_margin :
    (3/5 : ℝ) - (7/10)*(3/4+2/20+1/400) = 13/4000 := by ring

end Tect.GeometryOrder

import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.ExchangeLines

theorem pivot_polynomial (c d z g k h t : ℝ) :
    ((c-d+2*k*t+h*t^2)^2-z*(c-d+2*k*t+h*t^2))
      - ((c+2*(k+g)*t+h*t^2)^2-z*(c+2*(k+g)*t+h*t^2)) =
    (c-d)^2-z*(c-d)-(c^2-z*c) - 4*(d*k+g*(c-z/2))*t
      + (-2*d*h-8*g*k-4*g^2)*t^2 - 4*g*h*t^3 := by ring

theorem pivot_elimination (c d z g k h : ℝ) :
    d*(-2*d*h-8*g*k-4*g^2)+8*g*(d*k+g*(c-z/2)) =
    -2*(d^2*h-(4*c-2*z-2*d)*g^2) := by ring

theorem missing_wedge (u v : ℝ) :
    (-3/4)*(-5-u*v)-(1+u/2)*(1+v/2) =
    (11-2*(u+v)+2*u*v)/4 := by ring

theorem incompatible_quadratics (u : ℝ) :
    (2*u^2-16*u+5)-(2*u^2+2*u-1) = 6-18*u := by ring

theorem projected_shear (x y p b r f e : ℝ) :
    -(x-p*y)*b+r*(f-y*e) = r*f-x*b-y*(r*e-p*b) := by ring

theorem averaged_wedge (u t : ℝ) :
    2+u-(3+2*t)*u = 2*(1-u-u*t) := by ring

theorem low_curvature (u : ℝ) :
    -u/2+2*u*(u-1/4) = 2*u^2-u := by ring

theorem high_error_margin : (19/12 : ℝ)-14/9 = 1/36 := by ring

end Tect.ExchangeLines

import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryAsymmetry

theorem saddle_completion (a b d u z : ℝ) :
    a*(a*u^2+2*b*u*z+d*z^2) = (a*u+b*z)^2+(a*d-b^2)*z^2 := by ring

theorem signed_bispectrum (u v w k : ℝ) :
    k*(u^2-(-v)^2)-2*w*u*(-v) =
    -((-k)*(u^2-v^2)-2*w*u*v) := by ring

theorem phase_tilt (t r b w : ℝ) :
    -2*w*(t*r/2)*(-t*r*b/2) = w*t^2*r^2*b/2 := by ring

theorem restored_pair (p a r h e : ℝ) :
    p*(r+h)*(a-(r+h))+e-(p*r*(a-r)+e) =
    p*h*(a-2*r-h) := by ring

theorem cosine_split (x y z c d b m h : ℝ) :
    y*(c*x+d*z+2*b*y+4*m*y*(2*z^2-1)+h)
    = y*(c*x+d*z+2*b*y+4*m*y*(2*z^2-1))+y*h := by ring

theorem minmax_budget (p s u v : ℝ) :
    (p+u)-(s+v)-(p-s) = u-v := by ring

theorem quadrature_norm (u v t : ℝ) :
    (u+t*v)^2+(v-t*u)^2 = (1+t^2)*(u^2+v^2) := by ring

end Tect.GeometryAsymmetry

import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryRobustness

theorem projected_metric (k a b c : ℝ) :
    ((k+2*k-k)*a+(k+k-2*k)*b+(k+2*k-k)*c)/4 = k*(a+c)/2 := by ring

theorem right_angle (k a b : ℝ) :
    ((2*k+k-k)*a+(2*k+k-k)*a+(k+k-2*k)*b)/4 = k*a := by ring

theorem matched_drive (q z e step p : ℝ) :
    (p-e)*(q+z) - (p*q+step-e*(q+z)) = p*z-step := by ring

theorem triad_weight (a b h u v w : ℝ) :
    2*a*(a^2*u+2*a*b*v)+h*b*(a^2*w) =
    2*a^3*u+a^2*b*(4*v+h*w) := by ring

theorem null_restore (d b r t : ℝ) :
    d*(r+t)*(b-(r+t))-d*r*(b-r) = t*d*(b-2*r)-d*t^2 := by ring

theorem fixed_variation (A B z t : ℝ) :
    (1-(z+t)^2)*(3*A*(z+t)+B)-(1-z^2)*(3*A*z+B) =
    t*(3*A*(1-3*z^2)-2*z*B)-t^2*(9*A*z+B)-3*A*t^3 := by ring

theorem anisotropy (z : ℝ) :
    (1+2*z)*(1-z)^2-(1-2*z)*(1+z)^2 = 4*z^3 := by ring

theorem split_norm (x y z : ℝ) :
    (x+y)^2+(x+z)^2+(y+z)^2 =
    (x+y+z)^2+x^2+y^2+z^2 := by ring

theorem switch_monotone (r : ℝ) :
    2*r*(1+2*r)-2*(2+r^2) = 2*(r-1)*(r+2) := by ring

end Tect.GeometryRobustness

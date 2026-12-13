import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryGeneration

theorem fast_pair (c d x y z : ℝ) :
    (2*(c*x*(y+z)+d*y*z))^2 =
    4*c^2*x^2*(y+z)^2+8*c*d*x*(y+z)*y*z+
      d^2*(1+(2*y^2-1))*(1+(2*z^2-1)) := by ring

theorem slow_pair (a b x y z : ℝ) :
    2*(a*x+b*(y+z))^2 =
    2*(a*x)^2+4*a*b*x*(y+z)+2*b^2*(y^2+z^2)+4*b^2*y*z := by ring

theorem energy_repair (p b r : ℝ) :
    p*r*(b-r) = p*b*r-p*r^2 := by ring

theorem fast_gradient (k x y : ℝ) :
    (2*(4*k)*x+(2*k-4*k)*y)/4 = 2*k*x-k*y/2 := by ring

theorem slow_gradient (k x y : ℝ) :
    (2*(4*k)*x+(2*(2*k)-4*k)*y)/4 = 2*k*x := by ring

theorem forced_subtraction (s x ax b e ay : ℝ)
    (h : s*x-ax=b) :
    s*e*x-ay-(e*ax-ay) = e*b := by rw [← h]; ring

theorem subtract_square (x y a : ℝ) :
    (x+a*y)-a*y = x := by ring

theorem crossing_scale (d a c : ℝ) :
    c*(d*a)^2 = d*(c*d*a^2) := by ring

theorem secondary_test (c d q b s : ℝ) :
    c*((-1+s)-1)+d*(1-s)+q*b*((-1+s)^2+1)
       -(-2*c+d+2*q*b) = (c-d-2*q*b)*s+q*b*s^2 := by ring

end Tect.GeometryGeneration

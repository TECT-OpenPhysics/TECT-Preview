import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.ExchangeSlab

theorem exact_shell (a b c d : ℝ) :
    a*(b+d)^2+c*(b+d)-(a*b^2+c*b) =
    (2*a*b+c)*d+a*d^2 := by ring

theorem equal_gap (p a t : ℝ) :
    ((p+t+a)^2-(p+t)^2)-((p+a)^2-p^2) = 2*a*t := by ring

theorem diagonal_pair (x y z w : ℝ) :
    (x*w)^2+(y*z)^2-2*x*y*z*w = (x*w-y*z)^2 := by ring

theorem conic_interpolation (a b h x y n : ℝ) :
    (a*n^2+b*n)^2+(n*h)^2+2*(x*(a*n^2+b*n)+y*n*h) =
    a^2*n^4+2*a*b*n^3+(b^2+h^2+2*x*a)*n^2+2*(x*b+y*h)*n := by ring

theorem chord (a b z : ℝ) :
    a^2+2*z*a-(b^2+2*z*b) = (a-b)*(a+b+2*z) := by ring

theorem area_budget :
    (10*(51/100 : ℝ)-4-2*(489/1000))/2 = 61/1000 := by ring

theorem common_axis_margin :
    (2*(61/1000 : ℝ)-162/1000) = -1/25 := by ring

theorem balanced_shell :
    (2*(18/23 : ℝ)-3/2) = 3/46 := by ring

theorem balanced_tail :
    (3/10 : ℝ)*(1-18/23) = 3/46 := by ring

end Tect.ExchangeSlab

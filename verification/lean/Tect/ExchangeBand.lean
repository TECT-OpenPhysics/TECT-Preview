import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.ExchangeBand

theorem mixed_shift (a b c y z : ℝ) :
    y*a^2+z*a+(y*b^2+z*b)-(y*c^2+z*c)
    = y*a^2+z*a-(c-b)*(y*(c+b)+z) := by ring

theorem segment_force (a b x y t : ℝ) :
    (a+b)/2+t*(a-b) - ((x+y)/2+t*(x-y))
    = (1/2+t)*(a-x)+(1/2-t)*(b-y) := by ring

theorem cap_orthogonality (r x y a b z : ℝ) :
    (r+2*x+2*y+a+b+2*z)+r-(r+2*x+a)-(r+2*y+b) = 2*z := by ring

theorem opposite_charge (x y z w : ℝ) :
    (x*y)^2+(z*w)^2-2*x*y*z*w = (x*y-z*w)^2 := by ring

theorem remainder_margin : (7/2 : ℝ) - 20/2*(2/5) = -1/2 := by ring

theorem large_background (e : ℝ) :
    2-4+2*e+9/5 = -1/5+2*e := by ring

theorem modulation_margin :
    (3/20 : ℝ) + 3/1000 - (7/3-2)/2 = -41/3000 := by ring

theorem differentiated_small :
    ((3/10 : ℝ)-1)*(1-7/8) = -7/80 := by ring

theorem distance_exponent :
    (1/2 : ℝ)+(1-1/12)/2 = 23/24 := by ring

end Tect.ExchangeBand

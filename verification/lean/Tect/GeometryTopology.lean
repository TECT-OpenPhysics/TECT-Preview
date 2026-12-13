import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryTopology

theorem relative_bisector (u y s : ℝ) :
    (y+u)^2 - (y-s/2)^2 = u^2+(2*u+s)*y-s^2/4 := by ring

theorem upper_cap (u : ℝ) :
    (1+2*u)*(1/2-u) = 1/2-2*u^2 := by ring

theorem lower_cap (u : ℝ) :
    (1-2*u)*(1/2+u) = 1/2-2*u^2 := by ring

theorem cap_margin (u v w : ℝ) :
    (3/4-(u^2+v^2+w^2))-(1/2-2*u^2) =
      (1/2-2*v^2)+(1/2-2*w^2)-(3/4-(u^2+v^2+w^2)) := by ring

theorem distance_tag (u s : ℝ) :
    (s/2+u)^2 = s^2/4+s*u+u^2 := by ring

theorem product_norm (i j k : ℝ) :
    (i/2)^2+((j+k)/2)^2+((j-k)/2)^2 = (i^2+2*j^2+2*k^2)/4 := by ring

theorem secondary_corner (c d q m t : ℝ) :
    c*((-1+t)-1)+d*(1-t)+q*((-1+t)^2+1)+m*(2*(-1+t)^2-1)
    -(-2*c+d+2*q+m) =
    -(d-c+2*q+4*m)*t+(q+2*m)*t^2 := by ring

theorem charge_pair (r a p e h : ℝ) :
    p*r*(a-r)+e*h^2 = p*(a^2-(a-2*r)^2)/4+e*h^2 := by ring

theorem unequal_gap (x y : ℝ) :
    2*x*y = x^2+y^2-(x-y)^2 := by ring

end Tect.GeometryTopology

import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.GeometryPersistence

theorem transverse (s v d b m : ℝ) :
    d*(s+v)*(s-v)+b*((s+v)^2+(s-v)^2)+m*(2*(s+v)^2-1)*(2*(s-v)^2-1)
      = (d+2*b)*s^2+m*(2*s^2-1)^2+
        v^2*(2*b-d-4*m*(2*s^2+1)+4*m*v^2) := by ring

theorem diagonal (r c b m : ℝ) :
    2*c*(-1+r)+b*(-1+r)^2+m*(2*(-1+r)^2-1)^2-(-2*c+b+m)
      = -2*(b-c+4*m)*r+(b+20*m)*r^2-16*m*r^3+4*m*r^4 := by ring

theorem critical_radius (r c b m : ℝ) :
    c+(b-4*m)*(-1+r)+8*m*(-1+r)^3 =
    -(b-c+4*m)+r*(b+20*m-24*m*r+8*m*r^2) := by ring

theorem drop_at_pass (r a m : ℝ) :
    2*(r*(a-24*m*r+8*m*r^2))*r-a*r^2+16*m*r^3-4*m*r^4
      = r^2*(a-32*m*r+12*m*r^2) := by ring

theorem bias_slope (g k a b u v : ℝ) :
    g*a-k*b*(u-v) = (g-k)*a+k*(a-b*(u+v))+2*k*b*v := by ring

theorem trial_drop (r a m : ℝ) (h : a*r = m) :
    2*m*r-a*r^2 = m*r := by
  rw [show a*r^2 = m*r by rw [← h]; ring]
  ring

end Tect.GeometryPersistence

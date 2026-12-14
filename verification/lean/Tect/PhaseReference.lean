import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.PhaseReference

theorem reservoir_split (r q e p : ℝ) :
    r^2/2 + r^4/4 - e*p*r =
    (1+q)*r^2/2 - q^2/4 - e*(q+1/4)*p - e^2*p^2 +
    (r^2-q-2*e*p)^2/4 + e*p*(r-1/2)^2 := by ring

theorem potential_split (p c b : ℝ) :
    4*c*(c*p^3-b*p^2) + b^2*p = p*(2*c*p-b)^2 := by ring

theorem dispersion_floor (k z : ℝ) :
    8*(k*(k+z)/2)+z^2 = (2*k+z)^2 := by ring

theorem forced_band (energy baseline mass : ℝ)
    (h : baseline-mass/5 ≤ energy) (g : energy < baseline-1/200) :
    1/40 < mass := by linarith

theorem anchor_count (mass : ℝ) (h : 1/40 < mass) :
    243*(1/100:ℝ)^2 < mass := by linarith

theorem phase_real (a b x y : ℝ) :
    ((x+a)^2+(y+b)^2)-((x-a)^2+(y-b)^2) = 4*(x*a+y*b) := by ring

theorem phase_imag (a b x y : ℝ) :
    ((x-b)^2+(y+a)^2)-((x+b)^2+(y-a)^2) = 4*(y*a-x*b) := by ring

theorem root_error (a t eps : ℝ) (ha : 0 ≤ a) (ht : 0 ≤ t)
    (h : a^2 - t^2 ≤ eps) (g : t^2 - a^2 ≤ eps) :
    t*(t-a) ≤ eps ∧ t*(a-t) ≤ eps := by
  by_cases b : a ≤ t
  · constructor
    · nlinarith [mul_nonneg ha (sub_nonneg.mpr b)]
    · nlinarith [mul_nonneg ht (sub_nonneg.mpr b)]
  · have k := le_of_not_ge b
    constructor
    · nlinarith [mul_nonneg ht (sub_nonneg.mpr k)]
    · nlinarith [mul_nonneg ha (sub_nonneg.mpr k)]

theorem orbit_split (A D l x y : ℝ) :
    A*((1-x)^2+y^2) + D*((1+x)^2+y^2) =
    (A-l)*((1-x)^2+y^2)+(D-l)*((1+x)^2+y^2)+
    2*l*(1+x^2+y^2) := by ring

theorem odd_moments (b h : ℝ) :
    (b+h)^4-(b-h)^4 = 8*(b^3*h+b*h^3) := by ring

end Tect.PhaseReference

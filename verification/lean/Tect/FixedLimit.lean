import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.FixedLimit

-- Each retained complex coordinate of the skew term.
theorem box_skew (p x y : ℝ) : x * (p*y) + y * (-p*x) = 0 := by ring

-- Shift tested with -J and a signed defect (J = -i).
theorem pivot (a b x y s t : ℝ) :
    a*(y-s) + b*(-x-t) = -b*x+a*y-(a*s+b*t) := by ring

-- Second variation of B(z) p^2 / 2, displayed by polarization.
theorem polar (B L Q p h k x y : ℝ) :
    (B*(h+k)^2+2*L*(x+y)*p*(h+k)+Q*(x+y)^2*p^2/2)
    - (B*h^2+2*L*x*p*h+Q*x^2*p^2/2)
    - (B*k^2+2*L*y*p*k+Q*y^2*p^2/2) =
    2*(B*h*k+L*p*(x*k+y*h)+Q*x*y*p^2/2) := by ring

-- Absorb a shifted mixed error and square a tail bound.
theorem split (x y : ℝ) : 2*x*y ≤ x^2+y^2 := by
  nlinarith [sq_nonneg (x-y)]

theorem discarded (R W a : ℝ) (h : R ≤ W) :
    R*a^2 ≤ W*a^2 := mul_le_mul_of_nonneg_right h (sq_nonneg a)

theorem rate (d r E : ℝ) (hr : 0 ≤ r) (lo : d^2 ≤ E) (hi : E ≤ r^2) :
    d ≤ r := by
  by_contra! h
  have hp : 0 < (d-r)*(d+r) := mul_pos (by linarith) (by linarith)
  nlinarith

theorem pass_gap (x y a b e g : ℝ)
    (h : g ≤ x-y) (p : x-a ≤ e) (q : b-y ≤ e) :
    g-2*e ≤ a-b := by linarith

end Tect.FixedLimit

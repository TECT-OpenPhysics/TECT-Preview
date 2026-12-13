import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.ExchangeIncidence

theorem shifted_square (x g : ℝ) :
    (x - g/2)^2 = x^2 - g*x + g^2/4 := by ring

theorem mixed_dot (x y a b : ℝ) :
    (x+y)^2 - (a+y)^2 - (x+b)^2 + (a+b)^2 = 2*(x-a)*(y-b) := by ring

theorem kernel_rescale (h u v s t : ℝ)
    (hx : u^2 * s = h^2) (ht : t = h^2*v) :
    u^2 * (s - t) = h^2 * (1 - u^2*v) := by
  rw [mul_sub, hx, ht]
  ring

theorem minor_scale (k q : ℝ) :
    k*(k-1-2*q) - (k-1-q)*(k-q) = -q*(q+1) := by ring

theorem center_power (k q : ℝ) :
    k*((k-1-q)*(k-2-q)+2*q) - (k-2)*(k-1-q)*(k-q) =
    2*q*(q+1) := by ring

theorem weighted_cost :
    ((3*(1/4 : ℝ) + 1/2)/2 - 1) = -3/8 := by ring

end Tect.ExchangeIncidence

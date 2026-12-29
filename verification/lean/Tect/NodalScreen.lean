import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.NodalScreen

theorem shifted_cubic (n h : ℝ) :
    (n+h)^4 - n^4 = 4*h*n^3 + 6*h^2*n^2 + 4*h^3*n + h^4 := by ring

theorem sign_convolution (n : ℝ) :
    2*(n-2)*(n+2) - n*(n-2) - n*(n+2) = -8 := by ring

theorem paired_shift (x y a b : ℝ) :
    (x*a-y*b)^2 + (x*b+y*a)^2 = (x^2+y^2)*(a^2+b^2) := by ring

theorem carrier_mass (a : ℝ) :
    (1+a)^2 + (1-a)^2 = 2*(1+a^2) := by ring

theorem carrier_current (a c : ℝ) :
    c*(1+a)^2 - c*(1-a)^2 = 4*c*a := by ring

theorem path_density (x y f g : ℝ) (h : x^2+y^2=1) :
    (x*f)^2 + (y*g)^2 - f^2 = y^2*(g^2-f^2) := by
  nlinarith [congrArg (fun a : ℝ => a*f^2) h]

theorem sign_loss (q r p e : ℝ)
    (hq : 0 < q) (hr : q ≤ r) (hp : p ≤ q/4) (he : e ≤ q/4) :
    p-(r-e) < 0 := by linarith

theorem positive_window (a b : ℝ) (ha : 0 < a) (hb : 0 < b) :
    0 < a*b := mul_pos ha hb

end Tect.NodalScreen

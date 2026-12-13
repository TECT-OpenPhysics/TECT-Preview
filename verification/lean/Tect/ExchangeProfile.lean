import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Tect.ExchangeProfile

theorem pell_unit (x l : ℤ) :
    (24*x+115*l)^2-23*(5*x+24*l)^2 = x^2-23*l^2 := by ring

theorem pell_defect (x l : ℤ) :
    6*l^2+8*(x-5*l)^2-10*(x-4*l)^2 = -2*(x^2-23*l^2) := by ring

theorem phase_reduction (q l d g : ℝ) :
    (6*q+11*l^2)^2+(8*q+11*d^2)^2-(10*q+11*(l+d)^2)^2
      - g*((6*q+11*l^2)+(8*q+11*d^2)-(10*q+11*(l+d)^2)) =
    (22*(6*l^2+8*d^2-10*(l+d)^2)-4*g)*q
      + 121*(l^4+d^4-(l+d)^4) + 22*g*l*d := by ring

theorem rotation_imbalance (q l d : ℤ) :
    (6*q+11*l^2)+3*(8*q+11*d^2)-3*(10*q+11*(l+d)^2) =
    -22*l*(l+3*d) := by ring

theorem derivative_payment : (7/8 : ℝ)*(8/7) = 1 := by ring

theorem joint_payment : (7/8 : ℝ)*(25/84) = (5/8)*(5/12) := by ring

theorem joint_exponent : 2 - (5/8 : ℝ)*(5/12) = 167/96 := by ring

theorem tail_exponent : -(4/5 : ℝ)*(11/8) - 2 - 4/5 = -39/10 := by ring

end Tect.ExchangeProfile

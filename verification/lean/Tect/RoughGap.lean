import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.RoughGap

theorem pure_tail (v w : ℝ) (h : v^2/2 + w^2 = 0) : v = 0 ∧ w = 0 := by
  have hv : v^2 = 0 := by nlinarith [sq_nonneg v, sq_nonneg w]
  have hw : w^2 = 0 := by nlinarith
  constructor <;> by_contra! hn <;> nlinarith [sq_pos_of_ne_zero hn]

theorem norm_repair (r q a s t : ℝ)
    (h : a^2*r = r-s^2/2-t^2*q) :
    a^2*r + s^2/2 + t^2*q = r := by linarith

theorem quartic_split (d z : ℝ) :
    (d+z)^4 = d^4+4*d^3*z+6*d^2*z^2+4*d*z^3+z^4 := by ring

theorem monotone_bracket (u v b m : ℝ) (hb : 0 ≤ b)
    (h1 : u ≤ m-2*b) (h2 : m+2*b ≤ v) (h3 : -b ≤ m) (h4 : m ≤ b) :
    u ≤ 0 ∧ 0 ≤ v := by constructor <;> linarith

theorem quartic_control (a s p : ℝ) (h : a^2 ≤ p*s) :
    s^2/12 + 3*(a+s/3)^2/2 ≤ s^2/4+a*s+p*s/2+a^2 := by
  linarith

theorem charge_shift (g q l d : ℝ) (h : q+d/2 = 0) :
    -g+l*d/2 = -(g+l*q) := by rw [show q = -d/2 by linarith]; ring

theorem retained_gap (p m x y g : ℝ) (h : 2*g ≤ p-m)
    (a : p-x ≤ g/2) (b : y-m ≤ g/2) : g ≤ x-y := by linarith

end Tect.RoughGap

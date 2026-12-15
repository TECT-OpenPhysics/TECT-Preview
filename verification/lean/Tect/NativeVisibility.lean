import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.NativeVisibility

theorem relative_phase (a b : ℝ) (h : a^2+b^2=1) :
    (1-a)^2+b^2 = 2*(1-a) := by linarith

theorem phase_work (a b r x y : ℝ) :
    ((1-a)*y-b*r)+((1-a)*x+b*r) = (1-a)*(x+y) := by ring

theorem work_upper (a rho x y M : ℝ) (ha : a ≤ 1)
    (hx : x ≤ M*rho) (hy : y ≤ M*rho) :
    (1-a)*(x+y) ≤ M*(2*(1-a)*rho) := by
  have H := mul_nonneg (sub_nonneg.mpr ha) (show 0 ≤ 2*M*rho-(x+y) by linarith)
  linarith

theorem hessian_skew (u v : ℝ) : u*v+v*(-u)=0 := by ring

theorem quotient_rule (m q d dm dr dq : ℝ) (h : q*d=m)
    (g : dq*d=dm-q*dr) : dq*d^2 = dm*d-m*dr := by
  rw [← h]
  calc
    _ = (dq*d)*d := by ring
    _ = _ := by rw [g]; ring

theorem quartic_expansion (x k z w : ℝ) :
    (x^2-k)^2-z*(x^2-k)+w =
      x^4-(2*k+z)*x^2+(k^2+z*k+w) := by ring

theorem first_factor (n u v s : ℝ)
    (hn : 0 ≤ n) (h : s = u^2+v^2+n) : n ≤ s := by
  nlinarith [sq_nonneg u, sq_nonneg v]

theorem four_factors (l p q r s t : ℝ) (hl : 0 ≤ l)
    (a : l*p ≤ q) (b : l*q ≤ r) (c : l*r ≤ s) (d : l*s ≤ t) :
    l^4*p ≤ t := by
  have h1 := le_trans (mul_le_mul_of_nonneg_left a hl) b
  have h2 := le_trans (mul_le_mul_of_nonneg_left h1 hl) c
  have h3 := le_trans (mul_le_mul_of_nonneg_left h2 hl) d
  calc
    _ = l*(l*(l*(l*p))) := by ring
    _ ≤ t := h3

theorem weight_gap (a d L : ℝ) (h : L^2 < a*d^2) :
    L^2/2 - a*d^2 < -a*d^2/4 := by
  nlinarith [sq_nonneg L]

theorem absorb (l M R y err : ℝ) (h : 2*(M+l*R) ≤ l^2)
    (hy : 0 ≤ y) (k : l^2*y ≤ (M+l*R)*y+err) :
    l^2*y ≤ 2*err := by
  linarith [mul_le_mul_of_nonneg_right h hy]

theorem integrate_margin (r t volume c : ℝ)
    (h : t*volume*c^2 ≤ r) (ht : 0 < t) (hv : 0 < volume) (hc : 0 < c) :
    0 < r := by
  exact lt_of_lt_of_le (mul_pos (mul_pos ht hv) (pow_pos hc 2)) h

end Tect.NativeVisibility

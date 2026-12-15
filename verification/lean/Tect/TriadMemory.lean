import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.TriadMemory

theorem lattice_cut (k m n : ℕ) (hm : m < 2*k) (hn : 1 ≤ n) :
    m < 2*k*n := by
  have h := Nat.mul_le_mul_left (2*k) hn
  omega

theorem charge (a r : ℝ) (h : 3*a^2=2*r^2) : 3*a^2/2 = r^2 := by linarith

theorem quartic_shift (r e p : ℝ) :
    ((5/2)*r^4-r^4)/4+e*p*r=3*r^4/8+e*p*r := by ring

theorem orbit_lower (p r c : ℝ) (hp : 4*r^2 ≤ p) (hc : c ≤ 1) :
    4*r^2 ≤ 2*p*(1-c)+4*r^2*c^2 := by
  have h := mul_nonneg (sub_nonneg.mpr hp) (sub_nonneg.mpr hc)
  nlinarith [sq_nonneg (r*(1-c))]

theorem phase_cancel (x y a b : ℝ) :
    x*(y+b)-y*(x+a)=x*b-y*a := by ring

theorem product_imag (x y u v q : ℝ) :
    x*v-y*u=(x-q)*v-y*u+q*v := by ring

theorem time_margin (t : ℝ) (lo : 1/10000 ≤ t) (hi : t ≤ 1/8000) :
    13/1000000000 ≤ 22/100000*t - 9/10*t^2 := by
  have m := mul_nonneg (sub_nonneg.mpr lo) (sub_nonneg.mpr hi)
  linarith

theorem noise_sign (c e : ℝ) (hc : 13/1000000000 < c)
    (he : -(1/100000000) ≤ e) : 3/1000000000 < c + e := by linarith

theorem deterministic_gap (x y z a : ℝ) (hx : a < x) (hy : y < -a) :
    a < x-z ∨ a < z-y := by
  by_cases h : a < x-z
  · exact Or.inl h
  · exact Or.inr (by linarith)

end Tect.TriadMemory

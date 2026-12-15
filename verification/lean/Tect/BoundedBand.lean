import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.FieldSimp

namespace Tect.BoundedBand

theorem averaging_variance (h m : ℝ) (hm : 0 < m) :
    m^2 * (h / m)^2 / 3 = h^2 / 3 := by
  field_simp
  <;> ring

theorem response_scale (m h t : ℝ) (hm : 0 < m) (hh : 0 < h) :
    3 * ((m/h) * t) / m^2 = 3*t / (m*h) := by
  field_simp
  <;> ring

theorem total_budget (err bias tail noise eta eps : ℝ)
    (h : err ≤ bias + tail + noise) (hb : bias ≤ eta)
    (ht : tail < eta) (hn : noise < eta) (he : 4*eta ≤ eps)
    (hp : 0 < eta) : err < eps := by
  linarith

theorem local_gap (signal residual diff x y : ℝ)
    (hs : signal > 0) (hr : 2*residual ≤ signal)
    (hd : signal ≤ diff + residual) (he : diff ≤ x+y) :
    signal/4 ≤ x ∨ signal/4 ≤ y := by
  by_cases hx : signal/4 ≤ x
  · exact Or.inl hx
  · exact Or.inr (by linarith)

theorem edge_beat (B : ℝ) : (-B + 2*B = B) ∧ (-B - B + 2*B = 0) := by
  constructor <;> ring

end Tect.BoundedBand

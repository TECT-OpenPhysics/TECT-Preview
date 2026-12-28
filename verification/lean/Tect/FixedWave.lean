import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.FixedWave

theorem involution (x y a : ℝ) :
    (-x) * (-y) = x * y ∧ (-x) + a * (-y) = -(x + a*y) := by
  constructor <;> ring

-- Im(conj(d) b) = -Im(conj(b0) b), b = b0+d.
theorem reservoir_skew (u v x y : ℝ) :
    x*(v+y)-y*(u+x) = -(u*(v+y)-v*(u+x)) := by ring

-- The real part of (-i B) times a real transverse drive vanishes.
theorem real_drive (B h f g : ℝ) :
    0*f - (-B)*g + h = h+B*g := by ring

theorem relative_shift (s a p : ℝ) :
    (s^2/4+s*a+p*s/2+a^2) - (s^2/8-p*s/2) =
      (s+4*a)^2/8+p*s-a^2 := by ring

theorem cross_cutoff (A B s l t e : ℝ)
    (a : s*t - A ≤ e) (b : B + s*t ≤ e)
    (m : l*t ≤ s*t) (r : 2*e ≤ l*t) :
    l*t ≤ A - B := by linarith

theorem window (A B z d : ℝ) (g : z ≤ A-B) (r : d ≤ z) :
    d ≤ A-B := by linarith

theorem ambiguity (A B d pred : ℝ) (gap : d ≤ A-B) :
    d/2 ≤ A-pred ∨ d/2 ≤ pred-B := by
  by_cases h : d/2 ≤ A-pred
  · exact Or.inl h
  · exact Or.inr (by linarith)

end Tect.FixedWave

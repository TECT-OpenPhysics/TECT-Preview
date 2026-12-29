import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.SixthTransport

theorem exchange_cancel (e i : ℝ) :
    (4*e*i)/2 - 2*e*i = 0 := by ring

theorem mixed_cross (g a b c d q p k u : ℝ) :
    let y := g^2/6*(-k*(a+b-3*d/2)+q*(5*u^2/3-4*u^2/3)
                      +p*(10*u^2/3-2*u^2/3))
    let z := g/2*(k*(c-a)-q*2*u^2)
    3*(-2*g*y+g^2*z) =
      g^3*(k*(b+3*c/2-a/2-3*d/2)-u^2*(10*q+8*p)/3) := by
  dsimp
  ring

theorem axial_collect (g m n h a b c d r s t u v : ℝ) :
    let x := -(c+g^2*h/2)/2
    let z := g*(v-m*a)/2
    let y := (-g^2*(u+t)/2+g*(3*g*m*h/4+z))/3
    let j := g*(-m*b+(n-g^2*m)*d)/6
    let w := (-j+g^3*r/2+g*m*(b-c)/2+g^3*s/6+
       g*(m*x-3*g^2*m*h/4-2*g^2*m*h/3+y+g^2*m*h/4+n*a/2))/4
    24*(w-g*y-g*m*x/2+g^2*z/2-g*(n-g^2*m)*a/6) =
      g*(4*m*b-n*(a+d)+g^2*(m*(a+d)+3*(u+v+r+t)+s-10*m*h)) := by
  dsimp
  ring

theorem radial_shape (q : ℝ) :
    q^2*q-2*q^2*q^2+q^4 = q^3*(1-q) := by ring

theorem leading_scale (g m a : ℝ) : (2/5)*(g*m/24*a) = g*m*a/60 := by ring

theorem common_margin (s x y d : ℝ) (hs : d ≤ s)
    (hx : -d/4 ≤ x) (hy : -d/4 ≤ y) : d/2 ≤ s+x+y := by linarith

end Tect.SixthTransport

import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace Tect.PastCharge

theorem signed_drive (e d s w T : ℝ) :
    -2*e*(-e*d*(-T)^2/2 + (-33/1000*s+w)*(-T)^3/3) =
    e^2*d*T^2 + (2*e*T^3/3)*(-33/1000*s+w) := by ring

theorem corrected (s B C k w n t z : ℝ) (hz : z*(33/1000)*k=t) :
    C*t^2+z*(B-(B+k*(-33/1000*s+w)+n))-(s*t+C*t^2) =
    -z*(k*w+n) := by
  subst t
  ring

theorem masking (B S : ℝ) : S+(B-S)=B := by ring

theorem mask_interval (B S d : ℝ) (a : B-d ≤ S) (b : S ≤ B+d) :
    -d ≤ B-S ∧ B-S ≤ d := by constructor <;> linarith

theorem sign_plus (s sh : ℝ) (a : 225/1000000 ≤ s) (b : s-sh ≤ 141/1000000) :
    0 < sh := by linarith

theorem sign_minus (s sh : ℝ) (a : s ≤ -225/1000000) (b : sh-s ≤ 141/1000000) :
    sh < 0 := by linarith

theorem gap (x y : ℝ) (a : x ≤ 19/1000000000) (b : 2186/100000000000 ≤ y) :
    x < y := by linarith

theorem even_term (p r T e : ℝ) :
    r^2+e^2*(35/18)*p^2*T^2-r^2=(35/18)*(e*p*T)^2 := by ring

end Tect.PastCharge

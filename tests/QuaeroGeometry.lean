import Mathlib

/- Supplement to QUAERO Geometry. Algebra only. Not run in the release environment.
   X, Y are sums of edge means, d and e are diagonal means, and f is the
   alternating corner sum. A and B stand for 1/h and 1/k. -/
namespace QuaeroGeometry

theorem diagonal_factors (A B X Y d e f : ℝ) :
    let vp₁ := A * (X - 2*d)
    let vp₂ := B * (2*d - Y)
    let vm₁ := A * (2*e - X)
    let vm₂ := B * (2*e - Y)
    let w₁ := -f*A/2
    let w₂ := f*B/2
    let M := A^2 * (X-d-e) + B^2 * (Y-d-e)
    -2 * (w₁ * vp₁ + w₂ * vp₂ - (w₁ * vm₁ - w₂ * vm₂)) = 2*f*M ∧
    vm₁^2 + vm₂^2 - vp₁^2 - vp₂^2 = 4*(d-e)*M := by
  dsimp
  constructor <;> ring

theorem cubic_choice (a b c d z M : ℝ) :
    2 * (a + d - b - c) * M =
      3 * (4 * ((a + 4*z + d)/6 - (b + 4*z + c)/6) * M) := by
  ring

theorem quartic_example :
    (8:ℝ) / 3 > 0 ∧ (8:ℝ) * (5 - 10) / 45 = -8/9 := by
  norm_num

end QuaeroGeometry

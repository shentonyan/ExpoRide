import Mathlib

namespace ExpoRide

/-- The post-allowance dose saving is affine in a common road-contrast multiplier.
    Its minimum on an interval is attained at an endpoint. Here t normalises
    the multiplier to the interval [0,1]. -/
theorem worst_endpoint (a b t : ℝ) (ht : 0 ≤ t) (hu : t ≤ 1) :
    min a b ≤ (1 - t) * a + t * b := by
  by_cases h : a ≤ b
  · rw [min_eq_left h]
    nlinarith [mul_nonneg ht (sub_nonneg.mpr h)]
  · have g : b ≤ a := le_of_not_ge h
    rw [min_eq_right g]
    nlinarith [mul_nonneg (sub_nonneg.mpr hu) (sub_nonneg.mpr g)]

theorem robust_positive_iff (a b : ℝ) :
    (∀ t : ℝ, 0 ≤ t → t ≤ 1 → 0 < (1 - t) * a + t * b) ↔
      (0 < a ∧ 0 < b) := by
  constructor
  · intro h
    constructor
    · simpa using h 0 (by norm_num) (by norm_num)
    · simpa using h 1 (by norm_num) (by norm_num)
  · rintro ⟨ha, hb⟩ t ht hu
    exact lt_of_lt_of_le (lt_min ha hb) (worst_endpoint a b t ht hu)

end ExpoRide

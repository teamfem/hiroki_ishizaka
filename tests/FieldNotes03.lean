import Mathlib

/- Field Notes 03. Lean 4.37.1 with mathlib.
   Run: lake env lean FieldNotes03.lean
   Times are real numbers. The web controls use subsets of these intervals. -/
namespace FieldNotes03

-- A receives x, B receives 10 - x. Their targets are 6 and 14.
def worst (x : ℝ) := max (6 - x) (14 - (10 - x))
noncomputable def coverage (x : ℝ) := min (x / 6) ((10 - x) / 14)
def hidden (x : ℝ) := max (worst x) (worst (10 - x))

theorem sum_short (x : ℝ) (h : 0 ≤ x) (k : x ≤ 6) :
    max 0 (6-x) + max 0 (14-(10-x)) = 10 := by
  rw [max_eq_right (by linarith : 0 ≤ 6-x),
      max_eq_right (by linarith : 0 ≤ 14-(10-x))]
  ring

theorem equal (x : ℝ) : |x - (10-x)| = 0 ↔ x = 5 := by
  rw [abs_eq_zero]
  constructor <;> intro h <;> linarith

theorem loss (x : ℝ) : 5 ≤ worst x ∧ (worst x = 5 ↔ x = 1) := by
  have l : 6-x ≤ worst x := le_max_left _ _
  have r : 14-(10-x) ≤ worst x := le_max_right _ _
  refine ⟨by linarith, ?_⟩
  constructor
  · intro e
    linarith
  · rintro rfl
    norm_num [worst]

theorem fraction (x : ℝ) :
    coverage x ≤ 1/2 ∧ (coverage x = 1/2 ↔ x = 3) := by
  have l : coverage x ≤ x/6 := min_le_left _ _
  have r : coverage x ≤ (10-x)/14 := min_le_right _ _
  refine ⟨by linarith, ?_⟩
  constructor
  · intro e
    linarith
  · rintro rfl
    norm_num [coverage]

-- The larger signed deficit is always positive, even with unused time.
theorem unknown (x : ℝ) : 9 ≤ hidden x ∧ (hidden x = 9 ↔ x = 5) := by
  have l : 14-(10-x) ≤ hidden x :=
    le_trans (le_max_right _ _) (le_max_left (worst x) _)
  have r : 14-(10-(10-x)) ≤ hidden x :=
    le_trans (le_max_right _ _) (le_max_right _ (worst (10-x)))
  refine ⟨by linarith, ?_⟩
  constructor
  · intro e
    linarith
  · rintro rfl
    norm_num [hidden, worst]

-- Reports between 6 and 14. Utility is useful time, capped at need.
noncomputable def share (x y : ℝ) := 10*x/(x+y)
noncomputable def payoff (c x y : ℝ) := min c (share x y)
def Best (c x y : ℝ) :=
  ∀ z : ℝ, 6 ≤ z → z ≤ 14 → payoff c z y ≤ payoff c x y
def Nash (a b : ℝ) := Best 6 a b ∧ Best 14 b a

lemma grows (x y : ℝ) (lo : 6 ≤ x) (hi : x < 14) (hy : 6 ≤ y) :
    share x y < share 14 y := by
  unfold share
  apply (div_lt_div_iff₀ (by linarith) (by linarith)).mpr
  nlinarith [mul_pos (sub_pos.mpr hi) (show 0 < y by linarith)]

lemma top (c y : ℝ) (hy : 6 ≤ y) : Best c 14 y := by
  intro z hz hz'
  rcases hz'.eq_or_lt with rfl | lt
  · exact le_rfl
  · exact min_le_min le_rfl (grows z y hz lt hy).le

-- Only the deviation to the upper endpoint is required for necessity.
lemma forced (c x y : ℝ) (lo : 6 ≤ x) (hi : x ≤ 14) (hy : 6 ≤ y)
    (bound : share 14 y ≤ c) (test : payoff c 14 y ≤ payoff c x y) :
    x = 14 := by
  by_contra h
  have hlt := grows x y lo (lt_of_le_of_ne hi h) hy
  unfold payoff at test
  rw [min_eq_right bound] at test
  exact hlt.not_ge (test.trans (min_le_right _ _))

theorem equilibrium (a b : ℝ) (ha : 6 ≤ a) (ha' : a ≤ 14)
    (hb : 6 ≤ b) (hb' : b ≤ 14) : Nash a b ↔ a = 14 ∧ b = 14 := by
  constructor
  · rintro ⟨A,B⟩
    have cap : share 14 a ≤ 14 := by
      unfold share
      apply (div_le_iff₀ (by linarith)).mpr
      linarith
    have eb := forced 14 b a hb hb' ha cap (B 14 (by norm_num) le_rfl)
    subst b
    exact ⟨forced 6 a 14 ha ha' (by norm_num) (by norm_num [share])
      (A 14 (by norm_num) le_rfl), rfl⟩
  · rintro ⟨rfl,rfl⟩
    exact ⟨top 6 14 (by norm_num), top 14 14 (by norm_num)⟩

theorem allocation : share 6 14 = 3 ∧ share 14 6 = 7 ∧ share 14 14 = 5 := by
  norm_num [share]

#print axioms sum_short
#print axioms equal
#print axioms loss
#print axioms fraction
#print axioms unknown
#print axioms equilibrium
#print axioms allocation
end FieldNotes03

import Mathlib.Data.Nat.Basic

/- 現場の声から数学を考える 1
   Each possible early message selects one list of positions to sample.
   The precise target and baseline are known after the measurement.
   Original positions 1,...,n are represented by 0,...,n-1.
   Reproduction: in mathlib (Lean 4.36.0), lake env lean FieldNotes01.lean
-/
namespace FieldNotes01

/-- Can one decide equality to yesterday's reading, for every profile? -/
def Decides {α : Type} (a : α) (s : List ℕ) (i : ℕ) : Prop :=
  ∀ x y : ℕ → α, (∀ j ∈ s, x j = y j) → (x i = a ↔ y i = a)

theorem decides_iff {α : Type} {a b : α} (hne : b ≠ a) (s : List ℕ) (i : ℕ) :
    Decides a s i ↔ i ∈ s := by
  constructor
  · intro good
    by_contra hi
    have h := good (fun _ => a) (fun j => if j = i then b else a) (by
      intro j hj
      have hij : j ≠ i := by
        intro e
        exact hi (e ▸ hj)
      simp [hij])
    exact hne (by simpa using h.mp rfl)
  · intro hi x y h
    rw [h i hi]

/-- At most q distinct messages, each assigning at most k legal positions.
    The sender can select a suitable message for each possible target. -/
def Feasible {α : Type} (a : α) (n q k : ℕ) : Prop :=
  ∃ p : List (List ℕ), p.length ≤ q ∧
    (∀ s ∈ p, s.length ≤ k ∧ ∀ j ∈ s, j < n) ∧
    ∀ i < n, ∃ s ∈ p, Decides a s i

private theorem slots (p : List (List ℕ)) (k : ℕ) (h : ∀ s ∈ p, s.length ≤ k) :
    p.flatten.length ≤ p.length * k := by
  induction p with
  | nil => simp
  | cons s p ih =>
    have hs := h s (by simp)
    have hp := ih (fun t ht => h t (by simp [ht]))
    rw [List.flatten_cons, List.length_append, List.length_cons, Nat.succ_mul]
    omega

private theorem groups (n k q : ℕ) :
    ∃ p : List (List ℕ), p.length ≤ q ∧
      (∀ s ∈ p, s.length ≤ k ∧ ∀ j ∈ s, j < n) ∧
      ∀ i < n, i < q*k → ∃ s ∈ p, i ∈ s := by
  induction q with
  | zero =>
    refine ⟨[], by simp, by simp, ?_⟩
    simp
  | succ q ih =>
    obtain ⟨p, hq, hv, hc⟩ := ih
    let extra := List.range' (q*k) (min k (n-q*k))
    refine ⟨extra :: p, by simp [hq], ?_, ?_⟩
    · intro s hs
      rcases List.mem_cons.mp hs with rfl | h
      · constructor
        · simp [extra]
        · intro j hj
          obtain ⟨u, hu, he⟩ := List.mem_range'.mp hj
          rw [Nat.one_mul] at he
          omega
      · exact hv s h
    · intro i hi hcap
      rw [Nat.succ_mul] at hcap
      by_cases h : i < q*k
      · obtain ⟨s, hs, hi'⟩ := hc i hi h
        exact ⟨s, List.mem_cons_of_mem _ hs, hi'⟩
      · exact ⟨extra, by simp, List.mem_range'.mpr
          ⟨i-q*k, by omega, by rw [Nat.one_mul]; omega⟩⟩

theorem threshold {α : Type} {a b : α} (hne : b ≠ a) (n q k : ℕ) :
    Feasible a n q k ↔ n ≤ q*k := by
  constructor
  · rintro ⟨p, hq, hv, hc⟩
    have sub : List.range n ⊆ p.flatten := by
      intro i hi
      obtain ⟨s, hs, h⟩ := hc i (List.mem_range.mp hi)
      exact List.mem_flatten.mpr ⟨s, hs, (decides_iff hne s i).mp h⟩
    have le := List.nodup_range.length_le_of_subset sub
    rw [List.length_range] at le
    exact Nat.le_trans le (Nat.le_trans (slots p k fun s hs => (hv s hs).1) (Nat.mul_le_mul_right k hq))
  · intro hn
    obtain ⟨p, hq, hv, hc⟩ := groups n k q
    refine ⟨p, hq, hv, ?_⟩
    intro i hi
    obtain ⟨s, hs, h⟩ := hc i hi (by omega)
    exact ⟨s, hs, (decides_iff hne s i).mpr h⟩

example : ¬ Feasible 5 2 1 1 ∧ Feasible 5 2 2 1 := by
  simp only [threshold (show (8 : ℕ) ≠ 5 by decide)]
  decide

example : ¬ Feasible 5 6 2 2 ∧ Feasible 5 6 3 2 := by
  simp only [threshold (show (8 : ℕ) ≠ 5 by decide)]
  decide

#print axioms threshold
end FieldNotes01

import Mathlib.Data.Nat.Basic

/- Field Notes 02. In a mathlib project with Lean 4.37.1:
   lake env lean FieldNotes02.lean
   Counts and times (in seconds) are natural numbers.
   This file checks the counting and time inequalities in the model. -/
namespace FieldNotes02

-- r of ten envelopes are marked, four are requested.
-- h of those four have marks. The four cells of the table
-- have counts h, r-h, 4-h and 10-r-(4-h).
def Fits (r h : Nat) : Prop :=
  h <= r ∧ h <= 4 ∧ 4-h <= 10-r

def morning (h : Nat) : Nat := 5*h + 30*(4-h)

theorem least_hits (r : Nat) (hr : r <= 10) :
    Fits r (r-6) ∧ ∀ h, Fits r h → r-6 <= h := by
  unfold Fits
  constructor
  · omega
  · intro h hf
    omega

theorem worst (r : Nat) (hr : r <= 10) :
    Fits r (r-6) ∧ ∀ h, Fits r h → morning h <= morning (r-6) := by
  unfold Fits morning
  constructor
  · omega
  · intro h hf
    omega

theorem morning_limit (r : Nat) (hr : r <= 10) :
    (∀ h, Fits r h → morning h <= 60) ↔ 9 <= r := by
  obtain ⟨hf, hw⟩ := worst r hr
  constructor
  · intro H
    have ht := H (r-6) hf
    unfold morning at ht
    omega
  · intro h i hi
    have ht := hw i hi
    unfold morning at ht ⊢
    omega

theorem two_minutes (r : Nat) (hr : r <= 10) :
    120 <= 10*r + morning (r-6) ∧
    (10*r + morning (r-6) = 120 ↔ r = 0 ∨ r = 10) ∧
    ¬ (10*r <= 60 ∧ morning (r-6) <= 60) := by
  unfold morning
  omega

-- With normal lookup times, prepare all ten or none.
theorem comparison (m a : Nat) :
    10*a + 5*m < 30*m ↔ 10*a < 25*m := by
  omega

-- Three required envelopes are known and marked. Finding out which
-- three costs d seconds in total, within yesterday's budget.
theorem advance (d : Nat) :
    (d + 3*10 <= 60 ∧ ∀ h, 3 <= h → h <= 4 → morning h <= 60) ↔
    d <= 30 := by
  constructor
  · rintro ⟨hd, _⟩
    omega
  · intro hd
    constructor
    · omega
    · intro h hl hu
      unfold morning
      omega

-- Two schedules of the same length for one person. R includes
-- record preparation, P is contact time, O covers all other time.
theorem budget (r p o r' p' o' : Nat)
    (fixed : r + p + o = r' + p' + o') (other : o = o') :
    (p' > p ↔ r' < r) ∧ (r' > r → p' < p) := by
  omega

-- Move two minutes of recording to the second slot. A new memo
-- occupies m minutes of the first. Both slots last five minutes.
theorem memo (m : Nat) (hm : m <= 2) :
    (4-m) + 2 + m = 6 ∧ (4-m) + (1+m) = 5 ∧
    ((4-m > 2 ∧ (4-m)+2 < 6) ↔ m = 1) := by
  omega

#print axioms budget
#print axioms memo
#print axioms least_hits
#print axioms worst
#print axioms morning_limit
#print axioms two_minutes
#print axioms comparison
#print axioms advance
end FieldNotes02

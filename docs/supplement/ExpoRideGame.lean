import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum

/-!
ExpoRide, Appendix A. Check with `lake env lean ExpoRideGame.lean` in
a mathlib environment matching Lean 4.34.0. Monetary payoffs are real-valued
HK-cent equivalents. The continuous quote interval is distinct from the single
rule-based integer-cent quote used in the simulation.
-/
namespace ExpoRide

def effective (p δ : ℝ) : ℝ := p + (1 - p) * δ

theorem effective_bounds {p δ : ℝ} (hp : 0 < p) (hp1 : p ≤ 1)
    (hd : 0 ≤ δ) (hd1 : δ ≤ 1) :
    0 < effective p δ ∧ effective p δ ≤ 1 := by
  unfold effective
  exact ⟨by nlinarith [mul_nonneg (sub_nonneg.mpr hp1) hd],
    by nlinarith [mul_nonneg (sub_nonneg.mpr hp1) (sub_nonneg.mpr hd1)]⟩

def accepts (q b C : ℝ) : Prop := 0 < q * b - C

noncomputable def issueGain (q b C V F : ℝ) : ℝ := by
  classical
  exact (if accepts q b C then q * (V - b) else 0) - F

def detour (q b C V F : ℝ) : Prop := accepts q b C ∧ 0 < issueGain q b C V F

theorem platform_exits_if_rejected {q b C V F : ℝ} (hr : ¬ accepts q b C)
    (hF : 0 ≤ F) : issueGain q b C V F ≤ 0 := by
  simpa [issueGain, hr] using neg_nonpos.mpr hF

theorem detour_iff_interval {q b C V F : ℝ} (hq : 0 < q) :
    detour q b C V F ↔ C / q < b ∧ b < V - F / q := by
  constructor
  · rintro ⟨hr, hf⟩
    simp only [issueGain, ite_eq_left hr] at hf
    change 0 < q * b - C at hr
    refine ⟨(div_lt_iff₀ hq).2 (by linarith [mul_comm b q]), ?_⟩
    have hh : F / q < V - b := (div_lt_iff₀ hq).2 (by linarith [mul_comm (V-b) q])
    linarith
  · rintro ⟨hlo, hhi⟩
    have low := (div_lt_iff₀ hq).1 hlo
    have high := (div_lt_iff₀ hq).1 (show F / q < V - b by linarith)
    have hr : accepts q b C := by unfold accepts; linarith [mul_comm b q]
    refine ⟨hr, ?_⟩
    simp only [issueGain, ite_eq_left hr]
    linarith [mul_comm (V-b) q]

theorem exists_continuous_quote {q C V F : ℝ} (hq : 0 < q) :
    (∃ b : ℝ, detour q b C V F) ↔ (C + F) / q < V := by
  rw [add_div]
  constructor
  · rintro ⟨b, hb⟩
    obtain ⟨hl, hu⟩ := (detour_iff_interval hq).1 hb
    linarith
  · intro h
    obtain ⟨b, hl, hu⟩ := exists_between (show C / q < V - F / q by linarith)
    exact ⟨b, (detour_iff_interval hq).2 ⟨hl, hu⟩⟩

noncomputable def indicator (P : Prop) : ℝ := by
  classical
  exact if P then 1 else 0

def expedite (H K : ℝ) (routine fast : Prop) : Prop :=
  H * indicator routine < H * indicator fast - K

theorem expedite_iff_gain (H K : ℝ) (routine fast : Prop) :
    expedite H K routine fast ↔ K < H * (indicator fast - indicator routine) := by
  unfold expedite
  rw [mul_sub]
  constructor <;> intro h <;> linarith

theorem routine_if_already_participating {H K : ℝ} (hH : 0 ≤ H) (hK : 0 ≤ K)
    {routine fast : Prop} (hr : routine) : ¬ expedite H K routine fast := by
  by_cases hf : fast <;> simp [expedite, indicator, hr, hf] <;> linarith

-- Exact fractions from the printed replay row, not binary floating-point inputs.
def exampleDetour (p δ : ℝ) : Prop :=
  detour (effective p δ) 9 (78805 / 10000) 18 1

theorem routine_cutoff {δ : ℝ} (hd : 0 ≤ δ) :
    exampleDetour (75/100) δ ↔ (2261 : ℝ)/4500 < δ := by
  have hq : 0 < effective (75/100) δ := by unfold effective; linarith
  unfold exampleDetour
  rw [detour_iff_interval hq]
  constructor
  · intro h
    have hl := (div_lt_iff₀ hq).1 h.1
    unfold effective at hl
    linarith
  · intro h
    refine ⟨(div_lt_iff₀ hq).2 ?_, ?_⟩
    · unfold effective; linarith
    · have hb : 1 / effective (75/100) δ < 9 := (div_lt_iff₀ hq).2 (by unfold effective; linarith)
      linarith

theorem example_switch :
    expedite (14924/1000) 3 (exampleDetour (75/100) (50/100)) (exampleDetour (95/100) (50/100))
    ∧ ¬ expedite (14924/1000) 3 (exampleDetour (75/100) (51/100)) (exampleDetour (95/100) (51/100)) := by
  norm_num [expedite, indicator, exampleDetour, detour, accepts, issueGain, effective]

end ExpoRide

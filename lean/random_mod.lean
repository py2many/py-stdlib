set_option linter.unusedVariables false

def PosInt :=
  { n : Nat // n > 0 }

def NonEmptyLen :=
  { n : Nat // n > 0 }

def lcg_step_pm (state : Nat) : Nat :=
  Id.run
    (do
      let m : Nat := 2147483647
      let a : Nat := 48271
      let q : Nat := 44488
      let r : Nat := 3399
      let mut s : Nat := (state % m)
      if h1 : s ≤ 0 then
        s := 1
      let hi : Nat := (s / q)
      let lo : Nat := (s % q)
      let p : Nat := (a * lo)
      let t : Nat := (r * hi)
      if h2 : p > t then
        return (p - t)
      return ((m - t) + p))

def bounded_rand (raw : Nat) (span : Nat) (pre : raw ≥ 0 ∧ span > 0) : { r : Nat // (0 ≤ r ∧ r < span) } :=
  Id.run
    (do
      let rem : Nat := (raw % span)
      let out : Nat := (if rem ≥ span then 0 else rem)
      let ret : { r : Nat // (0 ≤ r ∧ r < span) } :=
        (⟨out, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def randint_from_raw (lo : Nat) (hi : Nat) (raw : Nat) (pre : lo ≤ hi ∧ raw ≥ 0) : { r : Nat // (lo ≤ r ∧ r ≤ hi) } :=
  Id.run
    (do
      let span : Nat := ((hi - lo) + 1)
      let rem : Nat := (raw % span)
      let offset : Nat := (if rem ≥ span then 0 else rem)
      let out : Nat := (lo + offset)
      let ret : { r : Nat // (lo ≤ r ∧ r ≤ hi) } :=
        (⟨out, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def is_in_range (val : Nat) (lo : Nat) (hi : Nat) : Bool :=
  (lo ≤ val && val ≤ hi)

theorem lcg_step_1_val : ((lcg_step_pm 1) == 48271) = true := by native_decide

theorem lcg_step_zero_recovers : ((lcg_step_pm 0) == 48271) = true := by native_decide

theorem bounded_rand_example : ((bounded_rand 17 5 (by omega)).val == 2) = true := by native_decide

theorem randint_from_raw_example : ((randint_from_raw 10 15 7 (by omega)).val == 11) = true := by native_decide

theorem randint_example_in_bounds : ((is_in_range (randint_from_raw 1 6 13 (by omega)).val 1 6) == true) = true := by
  native_decide

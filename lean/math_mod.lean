set_option linter.unusedVariables false

def NonNeg :=
  { n : Nat // n ≥ 0 }

def PosInt :=
  { n : Nat // n > 0 }

def clamp_nonneg (n : Nat) : { r : Nat // (r ≥ 0) } :=
  Id.run
    (do
      let mut out : Nat := n
      if h1 : n < 0 then
        out := 0
      let ret : { r : Nat // (r ≥ 0) } :=
        (⟨out, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def isqrt_nat (n : Nat) (pre : n ≥ 0) : Nat :=
  Id.run
    (do
      let mut i : Nat := 0
      while ((i + 1) * (i + 1)) ≤ n do
        i := i + 1
      return i)

def abs_f64 (x : Float) : Float :=
  Id.run
    (do
      if h1 : x < 0.0 then
        return (-(x))
      return x)

def max_f64 (a : Float) (b : Float) : Float :=
  Id.run
    (do
      if h1 : a ≥ b then
        return a
      return b)

def isclose_f64 (a : Float) (b : Float) (rel_tol : Float) (abs_tol : Float) : Bool :=
  Id.run
    (do
      if h1 : a == b then
        return true
      let diff : Float := (abs_f64 (a - b))
      let scale : Float := (max_f64 (abs_f64 a) (abs_f64 b))
      let tol : Float := (max_f64 (rel_tol * scale) abs_tol)
      return diff ≤ tol)

theorem isqrt_of_0 : ((isqrt_nat 0 (by omega)) == 0) = true := by native_decide

theorem isqrt_of_1 : ((isqrt_nat 1 (by omega)) == 1) = true := by native_decide

theorem isqrt_of_9 : ((isqrt_nat 9 (by omega)) == 3) = true := by native_decide

theorem isqrt_of_15 : ((isqrt_nat 15 (by omega)) == 3) = true := by native_decide

theorem isqrt_of_16 : ((isqrt_nat 16 (by omega)) == 4) = true := by native_decide

theorem clamp_nonneg_neg (n : Nat) : (clamp_nonneg n).val ≥ 0 := by omega

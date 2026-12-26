set_option linter.unusedVariables false

def PosInt :=
  { x : Nat // x > 0 }

def NonNeg :=
  { x : Nat // x ≥ 0 }

def NonZero :=
  { x : Nat // x ≠ 0 }

def require_pos (x : PosInt) (pre : x.val > 0) : Nat :=
  x.val

def abs_i64 (x : Int64) : Int64 :=
  Id.run
    (do
      if h1 : x ≥ 0 then
        return x
      else
        return (-(x)))

def min_i64 (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      if h1 : a ≤ b then
        return a
      else
        return b)

def max_i64 (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      if h1 : a ≥ b then
        return a
      else
        return b)

def sum_i64 (xs : List Int64) : Int64 :=
  Id.run
    (do
      let mut total : Int64 := 0
      let mut i : Nat := 0
      while i < (xs).length do
        let v : Int64 := xs[i]!
        total := (total + v)
        i := (i + 1)
      return total)

def divmod_q (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      if h1 : b == zero then
        return zero
      let q : Int64 := (a / b)
      let r : Int64 := (a - (q * b))
      let mut adj : Int64 := 0
      if h2 : r != zero then
        let r_pos : Int64 := (if r > zero then 1 else 0)
        let b_pos : Int64 := (if b > zero then 1 else 0)
        if h3 : r_pos == 0 then
          if h4 : b_pos == 1 then
            adj := one
          else
            adj := zero
        else
          if h5 : b_pos == 0 then
            adj := one
          else
            adj := zero
      return (q - adj))

def divmod_r (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : b == zero then
        return zero
      let q : Int64 := (divmod_q a b)
      let r : Int64 := (a - (q * b))
      return r)

def pow_i64 (base : Int64) (exp : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let two : Int64 := 2
      let mut res : Int64 := one
      let mut cur : Int64 := base
      let mut e : Int64 := exp
      while e > zero do
        if h1 : (e % two) == one then
          res := (res * cur)
        cur := (cur * cur)
        e := (e / two)
      return res)

def pow_mod_i64 (base : Int64) (exp : Int64) (modulus : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let two : Int64 := 2
      if h1 : modulus ≤ zero then
        return zero
      if h2 : modulus == one then
        return zero
      let mut res : Int64 := one
      let mut cur : Int64 := (divmod_r base modulus)
      let mut e : Int64 := exp
      while e > zero do
        if h3 : (e % two) == one then
          let prod : Int64 := (res * cur)
          res := (divmod_r prod modulus)
        let sq : Int64 := (cur * cur)
        cur := (divmod_r sq modulus)
        e := (e / two)
      return res)

def round_half_even_i64 (num : Int64) (den : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let two : Int64 := 2
      if h1 : den ≤ zero then
        return zero
      let q : Int64 := (divmod_q num den)
      let r : Int64 := (num - (q * den))
      let twice_r : Int64 := (two * r)
      let mut cmp_tag : Int64 := 0
      if h2 : twice_r < den then
        cmp_tag := 1
      else
        if h3 : twice_r > den then
          cmp_tag := 2
      let parity : Int64 := (divmod_r q two)
      if h4 : cmp_tag == 1 then
        return q
      else
        if h5 : cmp_tag == 2 then
          return (q + one)
        else
          if h6 : parity == 0 then
            return q
          else
            return (q + one))

theorem abs_nonneg_cases :
    (((abs_i64 (0 - 7)) == 7 && (abs_i64 7) == 7 && (abs_i64 0) == 0 && (abs_i64 (0 - 100)) ≥ 0)) = true := by
  native_decide

theorem min_max_ordering :
    (((min_i64 (0 - 5) 3) == (0 - 5) && (max_i64 (0 - 5) 3) == 3 && (min_i64 4 4) == 4 && (max_i64 4 4) == 4)) = true :=
  by native_decide

theorem sum_i64_basic : (((sum_i64 []) == 0 && (sum_i64 [1, (0 - 2), 3, 4]) == 6)) = true := by native_decide

theorem divmod_identity_cases :
    (((divmod_q 7 3) == 2 && (divmod_r 7 3) == 1 && (((divmod_q 7 3) * 3) + (divmod_r 7 3)) == 7 &&
                        (divmod_q (0 - 7) 3) == (0 - 3) &&
                      (divmod_r (0 - 7) 3) == 2 &&
                    (((divmod_q (0 - 7) 3) * 3) + (divmod_r (0 - 7) 3)) == (0 - 7) &&
                  (divmod_q 7 (0 - 3)) == (0 - 3) &&
                (divmod_r 7 (0 - 3)) == (0 - 2) &&
              (((divmod_q 7 (0 - 3)) * (0 - 3)) + (divmod_r 7 (0 - 3))) == 7 &&
            (divmod_q (0 - 7) (0 - 3)) == 2 &&
          (divmod_r (0 - 7) (0 - 3)) == (0 - 1) &&
        (((divmod_q (0 - 7) (0 - 3)) * (0 - 3)) + (divmod_r (0 - 7) (0 - 3))) == (0 - 7))) =
      true :=
  by native_decide

theorem pow_i64_basic :
    (((pow_i64 2 0) == 1 && (pow_i64 2 10) == 1024 && (pow_i64 (0 - 3) 3) == (0 - 27) && (pow_i64 (0 - 3) 2) == 9)) =
      true :=
  by native_decide

theorem pow_mod_i64_basic :
    (((pow_mod_i64 2 10 1000) == 24 && (pow_mod_i64 3 5 7) == 5 && (pow_mod_i64 5 0 1) == 0)) = true := by native_decide

theorem round_half_even_ties :
    (((round_half_even_i64 5 2) == 2 && (round_half_even_i64 7 2) == 4 && (round_half_even_i64 (0 - 5) 2) == (0 - 2) &&
            (round_half_even_i64 (0 - 7) 2) == (0 - 4) &&
          (round_half_even_i64 1 2) == 0 &&
        (round_half_even_i64 3 2) == 2)) =
      true :=
  by native_decide

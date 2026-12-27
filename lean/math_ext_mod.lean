set_option linter.unusedVariables false

def NonNeg :=
  { n : Nat // n ≥ 0 }

def PosInt :=
  { n : Nat // n > 0 }

def abs_i64 (x : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      return (if x ≥ zero then x else (zero - x)))

def _cmp_tag (a : Int64) (b : Int64) : Nat :=
  Id.run
    (do
      if h1 : a < b then
        return 1
      if h2 : a > b then
        return 2
      return 0)

def _floor_div_q (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      if h1 : b == zero then
        return zero
      let q : Int64 := (a / b)
      let r : Int64 := (a - (q * b))
      let mut adj : Int64 := zero
      if h2 : r != zero then
        let r_pos : Int64 := (if r > zero then one else zero)
        let b_pos : Int64 := (if b > zero then one else zero)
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

def _floor_div_r (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : b == zero then
        return zero
      let q : Int64 := (_floor_div_q a b)
      return (a - (q * b)))

def gcd_nat (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let mut x : Int64 := (abs_i64 a)
      let mut y : Int64 := (abs_i64 b)
      while y != zero do
        let r : Int64 := (x % y)
        x := y
        y := r
      return x)

def lcm_nat (a : Int64) (b : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : a == zero then
        return zero
      if h2 : b == zero then
        return zero
      let ax : Int64 := (abs_i64 a)
      let bx : Int64 := (abs_i64 b)
      let g : Int64 := (gcd_nat ax bx)
      return ((ax / g) * bx))

def factorial_nat (n : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      if h1 : n < zero then
        return zero
      let mut res : Int64 := one
      let mut i : Int64 := 2
      while i ≤ n do
        res := (res * i)
        i := (i + one)
      return res)

def comb_nat (n : Int64) (k : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      if h1 : n < zero then
        return zero
      if h2 : k < zero then
        return zero
      if h3 : k > n then
        return zero
      let mut kk : Int64 := k
      if h4 : kk > (n - kk) then
        kk := (n - kk)
      if h5 : kk == zero then
        return one
      let mut res : Int64 := one
      let mut i : Int64 := one
      while i ≤ kk do
        let num : Int64 := ((n - kk) + i)
        let g1 : Int64 := (gcd_nat res i)
        let res_s : Int64 := (res / g1)
        let i_s : Int64 := (i / g1)
        let num_s : Int64 := (num / i_s)
        res := (res_s * num_s)
        i := (i + one)
      return res)

def perm_nat (n : Int64) (k : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      if h1 : n < zero then
        return zero
      if h2 : k < zero then
        return zero
      if h3 : k > n then
        return zero
      let mut res : Int64 := one
      let mut i : Int64 := zero
      while i < k do
        res := (res * (n - i))
        i := (i + one)
      return res)

def frac_reduce_num (num : Int64) (den : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : den == zero then
        return zero
      if h2 : num == zero then
        return zero
      let g : Int64 := (gcd_nat num den)
      let mut n : Int64 := (num / g)
      if h3 : den < zero then
        n := (zero - n)
      return n)

def frac_reduce_den (num : Int64) (den : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      if h1 : den == zero then
        return zero
      if h2 : num == zero then
        return one
      let g : Int64 := (gcd_nat num den)
      let mut d : Int64 := (den / g)
      if h3 : d < zero then
        d := (zero - d)
      return d)

def frac_add_num (n1 : Int64) (d1 : Int64) (n2 : Int64) (d2 : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : d1 == zero then
        return zero
      if h2 : d2 == zero then
        return zero
      let g : Int64 := (gcd_nat d1 d2)
      let num : Int64 := ((n1 * (d2 / g)) + (n2 * (d1 / g)))
      let den : Int64 := ((d1 / g) * d2)
      return (frac_reduce_num num den))

def frac_add_den (n1 : Int64) (d1 : Int64) (n2 : Int64) (d2 : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : d1 == zero then
        return zero
      if h2 : d2 == zero then
        return zero
      let g : Int64 := (gcd_nat d1 d2)
      let num : Int64 := ((n1 * (d2 / g)) + (n2 * (d1 / g)))
      let den : Int64 := ((d1 / g) * d2)
      return (frac_reduce_den num den))

def frac_mul_num (n1 : Int64) (d1 : Int64) (n2 : Int64) (d2 : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : d1 == zero then
        return zero
      if h2 : d2 == zero then
        return zero
      let g1 : Int64 := (gcd_nat n1 d2)
      let g2 : Int64 := (gcd_nat n2 d1)
      let num : Int64 := ((n1 / g1) * (n2 / g2))
      let den : Int64 := ((d1 / g2) * (d2 / g1))
      return (frac_reduce_num num den))

def frac_mul_den (n1 : Int64) (d1 : Int64) (n2 : Int64) (d2 : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : d1 == zero then
        return zero
      if h2 : d2 == zero then
        return zero
      let g1 : Int64 := (gcd_nat n1 d2)
      let g2 : Int64 := (gcd_nat n2 d1)
      let num : Int64 := ((n1 / g1) * (n2 / g2))
      let den : Int64 := ((d1 / g2) * (d2 / g1))
      return (frac_reduce_den num den))

def dec_pow10_u64 (exp : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let ten : Int64 := 10
      if h1 : exp < zero then
        return zero
      let mut res : Int64 := one
      let mut i : Int64 := zero
      while i < exp do
        res := (res * ten)
        i := (i + one)
      return res)

def dec_round_half_even (num : Int64) (den : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let two : Int64 := 2
      if h1 : den ≤ zero then
        return zero
      let q : Int64 := (_floor_div_q num den)
      let r : Int64 := (num - (q * den))
      let parity : Int64 := (_floor_div_r q two)
      let __match_subj_1 := (_cmp_tag (two * r) den)
      if h2 : __match_subj_1 == 1 then
        return q
      else
        if h3 : __match_subj_1 == 2 then
          return (q + one)
        else
          if h4 : parity == 0 then
            return q
          else
            return (q + one))

def dec_round_half_up (num : Int64) (den : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let two : Int64 := 2
      if h1 : den ≤ zero then
        return zero
      let neg : Bool := num < zero
      let anum : Int64 := (if neg then (zero - num) else num)
      let q : Int64 := (anum / den)
      let r : Int64 := (anum - (q * den))
      let rounded : Int64 := (if (two * r) ≥ den then (q + one) else q)
      return (if neg then (zero - rounded) else rounded))

theorem abs_i64_nonneg_cases :
    (((abs_i64 (0 - 7)) == 7 && (abs_i64 7) == 7 && (abs_i64 0) == 0 && (abs_i64 (0 - 100)) ≥ 0)) = true := by
  native_decide

theorem gcd_symmetry_and_values :
    (((gcd_nat 0 0) == 0 && (gcd_nat 0 7) == 7 && (gcd_nat 7 0) == 7 && (gcd_nat 48 18) == 6 && (gcd_nat 18 48) == 6 &&
              (gcd_nat (0 - 48) 18) == 6 &&
            (gcd_nat 48 (0 - 18)) == 6 &&
          (gcd_nat (0 - 48) (0 - 18)) == 6 &&
        (gcd_nat 17 13) == 1)) =
      true :=
  by native_decide

theorem gcd_divisibility :
    (((gcd_nat 48 18) > 0 && (48 % (gcd_nat 48 18)) == 0 && (18 % (gcd_nat 48 18)) == 0 && (gcd_nat 105 45) > 0 &&
          (105 % (gcd_nat 105 45)) == 0 &&
        (45 % (gcd_nat 105 45)) == 0)) =
      true :=
  by native_decide

theorem lcm_identity :
    (((lcm_nat 0 5) == 0 && (lcm_nat 5 0) == 0 && (lcm_nat 4 6) == 12 && (lcm_nat 6 4) == 12 &&
            ((lcm_nat 4 6) * (gcd_nat 4 6)) == 24 &&
          (lcm_nat (0 - 12) 18) == 36 &&
        ((lcm_nat 12 18) * (gcd_nat 12 18)) == 216)) =
      true :=
  by native_decide

theorem factorial_values :
    (((factorial_nat 0) == 1 && (factorial_nat 1) == 1 && (factorial_nat 5) == 120 && (factorial_nat 6) == 720 &&
        (factorial_nat 10) == 3628800)) =
      true :=
  by native_decide

theorem comb_pascal_and_bounds :
    (((comb_nat 5 0) == 1 && (comb_nat 5 5) == 1 && (comb_nat 5 6) == 0 && (comb_nat 5 (0 - 1)) == 0 &&
              (comb_nat 6 2) == (comb_nat 6 4) &&
            (comb_nat 6 3) == ((comb_nat 5 2) + (comb_nat 5 3)) &&
          (comb_nat 7 3) == ((comb_nat 6 2) + (comb_nat 6 3)) &&
        (comb_nat 10 3) == 120)) =
      true :=
  by native_decide

theorem perm_values_and_identity :
    (((perm_nat 5 0) == 1 && (perm_nat 5 5) == (factorial_nat 5) && (perm_nat 5 6) == 0 &&
          (perm_nat 6 3) == ((comb_nat 6 3) * (factorial_nat 3)) &&
        (perm_nat 10 3) == 720)) =
      true :=
  by native_decide

theorem frac_canonical_form :
    (((frac_reduce_num 6 (0 - 8)) == (0 - 3) && (frac_reduce_den 6 (0 - 8)) == 4 &&
                                (frac_reduce_num (0 - 6) (0 - 8)) == 3 &&
                              (frac_reduce_den (0 - 6) (0 - 8)) == 4 &&
                            (frac_reduce_num 0 (0 - 5)) == 0 &&
                          (frac_reduce_den 0 (0 - 5)) == 1 &&
                        (gcd_nat (frac_reduce_num 12 18) (frac_reduce_den 12 18)) == 1 &&
                      (frac_add_num 1 2 1 3) == 5 &&
                    (frac_add_den 1 2 1 3) == 6 &&
                  (frac_add_num 1 6 1 3) == 1 &&
                (frac_add_den 1 6 1 3) == 2 &&
              (frac_mul_num 2 3 3 4) == 1 &&
            (frac_mul_den 2 3 3 4) == 2 &&
          (frac_mul_num (0 - 2) 3 3 5) == (0 - 2) &&
        (frac_mul_den (0 - 2) 3 3 5) == 5)) =
      true :=
  by native_decide

theorem dec_pow10_values :
    (((dec_pow10_u64 0) == 1 && (dec_pow10_u64 1) == 10 && (dec_pow10_u64 3) == 1000 && (dec_pow10_u64 6) == 1000000)) =
      true :=
  by native_decide

theorem dec_round_half_even_ties :
    (((dec_round_half_even 5 2) == 2 && (dec_round_half_even 7 2) == 4 && (dec_round_half_even (0 - 5) 2) == (0 - 2) &&
                    (dec_round_half_even (0 - 7) 2) == (0 - 4) &&
                  (dec_round_half_even 1 2) == 0 &&
                (dec_round_half_even 3 2) == 2 &&
              (dec_round_half_even 25 10) == 2 &&
            (dec_round_half_even 35 10) == 4 &&
          (dec_round_half_even 26 10) == 3 &&
        (dec_round_half_even 24 10) == 2)) =
      true :=
  by native_decide

theorem dec_round_half_up_ties :
    (((dec_round_half_up 5 2) == 3 && (dec_round_half_up 7 2) == 4 && (dec_round_half_up (0 - 5) 2) == (0 - 3) &&
                (dec_round_half_up (0 - 7) 2) == (0 - 4) &&
              (dec_round_half_up 24 10) == 2 &&
            (dec_round_half_up 25 10) == 3 &&
          (dec_round_half_up (0 - 25) 10) == (0 - 3) &&
        (dec_round_half_up (0 - 24) 10) == (0 - 2))) =
      true :=
  by native_decide

set_option linter.unusedVariables false

def NonNeg :=
  { n : Nat // n ≥ 0 }

def SampleCount :=
  { n : Nat // n ≥ 1 }

def sum_i64 (xs : List Int64) : Int64 :=
  Id.run
    (do
      let mut total : Int64 := 0
      for v in xs do
        total := (total + v)
      return total)

def mean_i64_floor (xs : List Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let mut n : Int64 := zero
      let mut s : Int64 := zero
      for v in xs do
        s := (s + v)
        n := (n + one)
      if h1 : n == zero then
        return zero
      let q : Int64 := (s / n)
      let r : Int64 := (s - (q * n))
      if h2 : r < zero then
        return (q - one)
      return q)

def _take_i64 (xs : List Int64) (n : Nat) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := 0
      while (i < n && i < (xs).length) do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

def _drop_i64 (xs : List Int64) (n : Nat) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := n
      while i < (xs).length do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

def _merge_i64 (left : List Int64) (right : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := 0
      let mut j : Nat := 0
      while (i < (left).length && j < (right).length) do
        let lv : Int64 := left[i]!
        let rv : Int64 := right[j]!
        if h1 : lv ≤ rv then
          out := out ++ [lv]
          i := (i + 1)
        else
          out := out ++ [rv]
          j := (j + 1)
      while i < (left).length do
        out := out ++ [left[i]!]
        i := (i + 1)
      while j < (right).length do
        out := out ++ [right[j]!]
        j := (j + 1)
      return out)

partial def sorted_i64 (xs : List Int64) : List Int64 :=
  Id.run
    (do
      if h1 : (xs).length ≤ 1 then
        return xs
      let mid : Nat := ((xs).length / 2)
      let left : List Int64 := (sorted_i64 (_take_i64 xs mid))
      let right : List Int64 := (sorted_i64 (_drop_i64 xs mid))
      return (_merge_i64 left right))

def is_sorted_i64 (xs : List Int64) : Bool :=
  Id.run
    (do
      if h1 : (xs).length ≤ 1 then
        return true
      let mut i : Nat := 0
      while (i + 1) < (xs).length do
        let a : Int64 := xs[i]!
        let b : Int64 := xs[(i + 1)]!
        if h2 : a > b then
          return false
        i := (i + 1)
      return true)

def median_i64_x2 (xs : List Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let n : Nat := (xs).length
      if h1 : n == 0 then
        return zero
      let s : List Int64 := (sorted_i64 xs)
      let mid : Nat := (n / 2)
      if h2 : (n % 2) == 1 then
        let v : Int64 := s[mid]!
        return (v + v)
      let lo : Int64 := s[(mid - 1)]!
      let hi : Int64 := s[mid]!
      return (lo + hi))

def mode_index_i64 (xs : List Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let n : Nat := (xs).length
      if h1 : n == 0 then
        return (zero - one)
      let mut best_idx : Int64 := zero
      let mut cur_idx : Int64 := zero
      let mut best_count : Nat := 0
      let mut i : Nat := 0
      while i < n do
        let val : Int64 := xs[i]!
        let mut first_seen : Bool := true
        let mut p : Nat := 0
        while p < i do
          if h2 : xs[p]! == val then
            first_seen := false
          p := (p + 1)
        if h3 : first_seen then
          let mut cnt : Nat := 0
          let mut j : Nat := i
          while j < n do
            if h4 : xs[j]! == val then
              cnt := (cnt + 1)
            j := (j + 1)
          if h5 : cnt > best_count then
            best_count := cnt
            best_idx := cur_idx
        i := (i + 1)
        cur_idx := (cur_idx + one)
      return best_idx)

def mean_f64 (xs : List Float) : Float :=
  Id.run
    (do
      let n : Nat := (xs).length
      if h1 : n == 0 then
        return 0.0
      let mut total : Float := 0.0
      let mut i : Nat := 0
      while i < n do
        let v : Float := xs[i]!
        total := (total + v)
        i := (i + 1)
      return (total / (Float.ofNat n)))

def variance_f64 (xs : List Float) (ddof : Nat) : Float :=
  Id.run
    (do
      let n : Nat := (xs).length
      let denom : Nat := (n - ddof)
      if h1 : denom ≤ 0 then
        return 0.0
      let m : Float := (mean_f64 xs)
      let mut acc : Float := 0.0
      let mut i : Nat := 0
      while i < n do
        let v : Float := xs[i]!
        let d : Float := (v - m)
        acc := (acc + (d * d))
        i := (i + 1)
      return (acc / (Float.ofNat denom)))

def _take_f64 (xs : List Float) (n : Nat) : List Float :=
  Id.run
    (do
      let mut out : List Float := []
      let mut i : Nat := 0
      while (i < n && i < (xs).length) do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

def _drop_f64 (xs : List Float) (n : Nat) : List Float :=
  Id.run
    (do
      let mut out : List Float := []
      let mut i : Nat := n
      while i < (xs).length do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

def _merge_f64 (left : List Float) (right : List Float) : List Float :=
  Id.run
    (do
      let mut out : List Float := []
      let mut i : Nat := 0
      let mut j : Nat := 0
      while (i < (left).length && j < (right).length) do
        let lv : Float := left[i]!
        let rv : Float := right[j]!
        if h1 : lv ≤ rv then
          out := out ++ [lv]
          i := (i + 1)
        else
          out := out ++ [rv]
          j := (j + 1)
      while i < (left).length do
        out := out ++ [left[i]!]
        i := (i + 1)
      while j < (right).length do
        out := out ++ [right[j]!]
        j := (j + 1)
      return out)

partial def sorted_f64 (xs : List Float) : List Float :=
  Id.run
    (do
      if h1 : (xs).length ≤ 1 then
        return xs
      let mid : Nat := ((xs).length / 2)
      let left : List Float := (sorted_f64 (_take_f64 xs mid))
      let right : List Float := (sorted_f64 (_drop_f64 xs mid))
      return (_merge_f64 left right))

def median_f64 (xs : List Float) : Float :=
  Id.run
    (do
      let n : Nat := (xs).length
      if h1 : n == 0 then
        return 0.0
      let s : List Float := (sorted_f64 xs)
      let mid : Nat := (n / 2)
      if h2 : (n % 2) == 1 then
        let v : Float := s[mid]!
        return v
      let a : Float := s[(mid - 1)]!
      let b : Float := s[mid]!
      let two : Float := 2.0
      return ((a + b) / two))

theorem sum_and_mean_bounds :
    (((sum_i64 []) == 0 && (sum_i64 [2, 4, 6, 8]) == 20 && (mean_i64_floor [2, 4, 6, 8]) == 5 &&
                      ((mean_i64_floor [2, 4, 6, 8]) * 4) ≤ (sum_i64 [2, 4, 6, 8]) &&
                    (sum_i64 [2, 4, 6, 8]) ≤ (((mean_i64_floor [2, 4, 6, 8]) + 1) * 4) &&
                  (mean_i64_floor [1, 2, 4]) == 2 &&
                ((mean_i64_floor [1, 2, 4]) * 3) ≤ (sum_i64 [1, 2, 4]) &&
              (sum_i64 [1, 2, 4]) ≤ (((mean_i64_floor [1, 2, 4]) + 1) * 3) &&
            (mean_i64_floor [(0 - 5), (0 - 2), 1]) == (0 - 2) &&
          ((mean_i64_floor [(0 - 5), (0 - 2), 1]) * 3) ≤ (sum_i64 [(0 - 5), (0 - 2), 1]) &&
        (sum_i64 [(0 - 5), (0 - 2), 1]) ≤ (((mean_i64_floor [(0 - 5), (0 - 2), 1]) + 1) * 3))) =
      true :=
  by native_decide

theorem sorted_i64_verified :
    (((sorted_i64 [9, (0 - 3), 4, 4, 1, 0, (0 - 7)]) == [(0 - 7), (0 - 3), 0, 1, 4, 4, 9] &&
        (is_sorted_i64 (sorted_i64 [9, (0 - 3), 4, 4, 1, 0, (0 - 7)])))) =
      true :=
  by native_decide

theorem median_i64_x2_cases :
    (((median_i64_x2 [7]) == 14 && (median_i64_x2 [9, 1, 5]) == 10 && (median_i64_x2 [1, 2, 3, 4]) == 5 &&
          (median_i64_x2 [10, (0 - 2), 4, 0]) == 4 &&
        (median_i64_x2 [(0 - 5), (0 - 1), (0 - 3)]) == (0 - 6))) =
      true :=
  by native_decide

theorem mode_index_cases :
    (((mode_index_i64 []) == (0 - 1) && (mode_index_i64 [42]) == 0 && (mode_index_i64 [1, 2, 2, 3, 3, 3]) == 3 &&
            (mode_index_i64 [5, 1, 1, 5, 2]) == 0 &&
          (mode_index_i64 [3, 1, 2, 2, 1]) == 1 &&
        (mode_index_i64 [(0 - 1), 2, (0 - 1), 3]) == 0)) =
      true :=
  by native_decide

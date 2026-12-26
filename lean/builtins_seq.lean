set_option linter.unusedVariables false

def NonNeg :=
  { x : Nat // x ≥ 0 }

def PosStep :=
  { s : Nat // s > 0 }

def _sign_tag (step : Int64) : Nat :=
  Id.run
    (do
      if h1 : step > 0 then
        return 1
      if h2 : step < 0 then
        return 2
      return 0)

def range_len (start : Int64) (stop : Int64) (step : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let __match_subj_1 := (_sign_tag step)
      if h1 : __match_subj_1 == 1 then
        return (if start < stop then ((((stop - start) - one) / step) + one) else zero)
      else
        if h2 : __match_subj_1 == 2 then
          return (if start > stop then ((((start - stop) - one) / (-(step))) + one) else zero)
        else
          return zero)

def range_at (start : Int64) (step : Int64) (idx : Int64) : Int64 :=
  Id.run
    (do
      let r : Int64 := (start + (idx * step))
      return r)

def _clamp_fwd (x : Int64) (length : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : x < zero then
        return zero
      if h2 : x > length then
        return length
      return x)

def _clamp_rev (x : Int64) (length : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let neg1 : Int64 := (zero - one)
      let hi : Int64 := (length - one)
      if h1 : x < neg1 then
        return neg1
      if h2 : x ≥ length then
        return hi
      return x)

def slice_clamp_start (length : Int64) (start : Int64) (step : Int64) : Int64 :=
  Id.run
    (do
      let s : Int64 := (if start < 0 then (start + length) else start)
      return (if step ≥ 0 then (_clamp_fwd s length) else (_clamp_rev s length)))

def slice_clamp_stop (length : Int64) (stop : Int64) (step : Int64) : Int64 :=
  Id.run
    (do
      let e : Int64 := (if stop < 0 then (stop + length) else stop)
      return (if step ≥ 0 then (_clamp_fwd e length) else (_clamp_rev e length)))

def slice_len (length : Int64) (start : Int64) (stop : Int64) (step : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      if h1 : step == zero then
        return zero
      let cs : Int64 := (slice_clamp_start length start step)
      let ce : Int64 := (slice_clamp_stop length stop step)
      let r : Int64 := (range_len cs ce step)
      return r)

def merge_i64 (left : List Int64) (right : List Int64) : List Int64 :=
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

def take_i64 (xs : List Int64) (n : Nat) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := 0
      while (i < n && i < (xs).length) do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

def drop_i64 (xs : List Int64) (n : Nat) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := n
      while i < (xs).length do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

partial def mergesort_i64 (xs : List Int64) : List Int64 :=
  Id.run
    (do
      if h1 : (xs).length ≤ 1 then
        return xs
      let mid : Nat := ((xs).length / 2)
      let left : List Int64 := (mergesort_i64 (take_i64 xs mid))
      let right : List Int64 := (mergesort_i64 (drop_i64 xs mid))
      return (merge_i64 left right))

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

def reverse_i64 (xs : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := (xs).length
      while i > 0 do
        i := (i - 1)
        out := out ++ [xs[i]!]
      return out)

def all_bool (xs : List Bool) : Bool :=
  Id.run
    (do
      for flag in xs do
        if h1 : !(flag) then
          return false
      return true)

def any_bool (xs : List Bool) : Bool :=
  Id.run
    (do
      for flag in xs do
        if h1 : flag then
          return true
      return false)

def map_add_i64 (xs : List Int64) (delta : Int64) : List Int64 :=
  Id.run
    (do
      let add_fn := (fun v => (v + delta))
      return (xs).map (fun v => (add_fn v)))

def filter_gt_i64 (xs : List Int64) (threshold : Int64) : List Int64 :=
  Id.run
    (do
      let pred := (fun v => v > threshold)
      return (xs).filter (fun v => (pred v)))

theorem range_len_cases :
    (((range_len 0 10 2) == 5 && (range_len 0 10 3) == 4 && (range_len 10 0 (0 - 3)) == 4 && (range_len 10 0 1) == 0 &&
          (range_len 0 10 (0 - 1)) == 0 &&
        (range_at 2 3 4) == 14)) =
      true :=
  by native_decide

theorem slice_clamp_bounds :
    (((slice_clamp_start 10 (0 - 3) 1) == 7 && (slice_clamp_stop 10 20 1) == 10 &&
              (slice_clamp_start 10 (0 - 20) 1) == 0 &&
            (slice_clamp_start 10 20 (0 - 1)) == 9 &&
          (slice_clamp_stop 10 (0 - 20) (0 - 1)) == (0 - 1) &&
        (slice_len 10 1 8 2) == 4)) =
      true :=
  by native_decide

theorem mergesort_verified :
    (((mergesort_i64 [5, (0 - 2), 9, 1, 5, 0, (0 - 7), 3]) == [(0 - 7), (0 - 2), 0, 1, 3, 5, 5, 9] &&
        (is_sorted_i64 (mergesort_i64 [5, (0 - 2), 9, 1, 5, 0, (0 - 7), 3])))) =
      true :=
  by native_decide

theorem reverse_involution :
    (((reverse_i64 (reverse_i64 [1, 2, 3, 4, 5])) == [1, 2, 3, 4, 5] && (reverse_i64 [1, 2, 3]) == [3, 2, 1])) = true :=
  by native_decide

theorem all_any_laws :
    (((all_bool []) && !((any_bool [])) && (all_bool [true, true]) && !((all_bool [true, false])) &&
          (any_bool [false, true]) &&
        !((any_bool [false, false])))) =
      true :=
  by native_decide

theorem map_filter_laws :
    (((map_add_i64 [1, 2, 3] 10) == [11, 12, 13] && (filter_gt_i64 [1, 5, 2, 8, 3] 3) == [5, 8])) = true := by
  native_decide

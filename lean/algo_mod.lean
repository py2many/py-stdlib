set_option linter.unusedVariables false

def NonNeg :=
  { n : Nat // n ≥ 0 }

def clamp_index (idx : Nat) (length : Nat) (pre : length ≥ 0) : { r : Nat // (r ≥ 0 ∧ r ≤ length) } :=
  Id.run
    (do
      let out : Nat := (if idx < 0 then 0 else (if idx > length then length else idx))
      let ret : { r : Nat // (r ≥ 0 ∧ r ≤ length) } :=
        (⟨out, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def _copy_i64 (xs : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      for i in (List.range (xs).length) do
        out := out ++ [xs[i]!]
      return out)

def bisect_left_i64 (xs : List Int64) (x : Int64) (lo : Nat) (hi : Nat) : Nat :=
  Id.run
    (do
      let n : Nat := (xs).length
      let mut left : Nat := (clamp_index lo n (by omega)).val
      let mut right : Nat := (clamp_index hi n (by omega)).val
      while left < right do
        let mid : Nat := (left + ((right - left) / 2))
        if h1 : xs[mid]! < x then
          left := (mid + 1)
        else
          right := mid
      return left)

def bisect_right_i64 (xs : List Int64) (x : Int64) (lo : Nat) (hi : Nat) : Nat :=
  Id.run
    (do
      let n : Nat := (xs).length
      let mut left : Nat := (clamp_index lo n (by omega)).val
      let mut right : Nat := (clamp_index hi n (by omega)).val
      while left < right do
        let mid : Nat := (left + ((right - left) / 2))
        if h1 : x < xs[mid]! then
          right := mid
        else
          left := (mid + 1)
      return left)

def bisect_left_f64 (xs : List Float) (x : Float) (lo : Nat) (hi : Nat) : Nat :=
  Id.run
    (do
      let n : Nat := (xs).length
      let mut left : Nat := (clamp_index lo n (by omega)).val
      let mut right : Nat := (clamp_index hi n (by omega)).val
      while left < right do
        let mid : Nat := (left + ((right - left) / 2))
        if h1 : xs[mid]! < x then
          left := (mid + 1)
        else
          right := mid
      return left)

def bisect_right_f64 (xs : List Float) (x : Float) (lo : Nat) (hi : Nat) : Nat :=
  Id.run
    (do
      let n : Nat := (xs).length
      let mut left : Nat := (clamp_index lo n (by omega)).val
      let mut right : Nat := (clamp_index hi n (by omega)).val
      while left < right do
        let mid : Nat := (left + ((right - left) / 2))
        if h1 : x < xs[mid]! then
          right := mid
        else
          left := (mid + 1)
      return left)

def is_min_heap_i64 (xs : List Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (xs).length
      let mut i : Nat := 1
      while i < n do
        let parent : Nat := ((i - 1) / 2)
        if h1 : xs[parent]! > xs[i]! then
          return false
        i := (i + 1)
      return true)

def is_sorted_asc_i64 (xs : List Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (xs).length
      if h1 : n ≤ 1 then
        return true
      let mut i : Nat := 0
      while (i + 1) < n do
        if h2 : xs[i]! > xs[(i + 1)]! then
          return false
        i := (i + 1)
      return true)

def is_sorted_desc_i64 (xs : List Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (xs).length
      if h1 : n ≤ 1 then
        return true
      let mut i : Nat := 0
      while (i + 1) < n do
        if h2 : xs[i]! < xs[(i + 1)]! then
          return false
        i := (i + 1)
      return true)

def heap_siftdown_i64 (heap : List Int64) (startpos : Nat) (pos : Nat) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := (_copy_i64 heap)
      let n : Nat := (out).length
      if h1 : n == 0 then
        return out
      if h2 : pos < 0 then
        return out
      if h3 : pos ≥ n then
        return out
      let mut cur : Nat := pos
      let newitem : Int64 := out[cur]!
      while cur > startpos do
        let parentpos : Nat := ((cur - 1) / 2)
        let parent : Int64 := out[parentpos]!
        if h4 : newitem < parent then
          out := out.set cur parent
          cur := parentpos
        else
          break
      out := out.set cur newitem
      return out)

def heap_siftup_i64 (heap : List Int64) (pos : Nat) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := (_copy_i64 heap)
      let endpos : Nat := (out).length
      if h1 : endpos == 0 then
        return out
      if h2 : pos < 0 then
        return out
      if h3 : pos ≥ endpos then
        return out
      let startpos : Nat := pos
      let mut cur : Nat := pos
      let newitem : Int64 := out[cur]!
      let mut childpos : Nat := ((2 * cur) + 1)
      while childpos < endpos do
        let rightpos : Nat := (childpos + 1)
        if h4 : (rightpos < endpos && out[rightpos]! < out[childpos]!) then
          childpos := rightpos
        out := out.set cur out[childpos]!
        cur := childpos
        childpos := ((2 * cur) + 1)
      out := out.set cur newitem
      return (heap_siftdown_i64 out startpos cur))

def heapify_i64 (xs : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := (_copy_i64 xs)
      let n : Nat := (out).length
      let mut i : Nat := (n / 2)
      while i > 0 do
        i := (i - 1)
        out := (heap_siftup_i64 out i)
      return out)

def heappush_i64 (heap : List Int64) (item : Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      for i in (List.range (heap).length) do
        out := out ++ [heap[i]!]
      out := out ++ [item]
      return (heap_siftdown_i64 out 0 ((out).length - 1)))

def heappop_i64 (heap : List Int64) : List Int64 :=
  Id.run
    (do
      let n : Nat := (heap).length
      if h1 : n == 0 then
        return []
      if h2 : n == 1 then
        return [heap[0]!]
      let popped : Int64 := heap[0]!
      let last : Int64 := heap[(n - 1)]!
      let mut trimmed : List Int64 := []
      for i in (List.range (n - 1)) do
        trimmed := trimmed ++ [heap[i]!]
      trimmed := trimmed.set 0 last
      let sifted : List Int64 := (heap_siftup_i64 trimmed 0)
      let mut out : List Int64 := [popped]
      for i in (List.range (sifted).length) do
        out := out ++ [sifted[i]!]
      return out)

def _tail_i64 (xs : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := 1
      while i < (xs).length do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

def nsmallest_i64 (xs : List Int64) (n : Nat) : List Int64 :=
  Id.run
    (do
      if h1 : n ≤ 0 then
        return []
      if h2 : (xs).length == 0 then
        return []
      let limit : Nat := (if n < (xs).length then n else (xs).length)
      let mut h : List Int64 := (heapify_i64 xs)
      let mut out : List Int64 := []
      for _step in (List.range limit) do
        let mut cur : List Int64 := []
        for idx in (List.range (h).length) do
          cur := cur ++ [h[idx]!]
        let step_res : List Int64 := (heappop_i64 cur)
        if h3 : (step_res).length == 0 then
          break
        out := out ++ [step_res[0]!]
        h := (_tail_i64 step_res)
      return out)

def nlargest_i64 (xs : List Int64) (n : Nat) : List Int64 :=
  Id.run
    (do
      if h1 : n ≤ 0 then
        return []
      let total : Nat := (xs).length
      if h2 : total == 0 then
        return []
      if h3 : n ≥ total then
        let asc : List Int64 := (nsmallest_i64 xs total)
        let mut rev : List Int64 := []
        let mut i : Nat := (asc).length
        while i > 0 do
          i := (i - 1)
          rev := rev ++ [asc[i]!]
        return rev
      let mut first_n : List Int64 := []
      for i in (List.range n) do
        first_n := first_n ++ [xs[i]!]
      let mut h : List Int64 := (heapify_i64 first_n)
      let mut j : Nat := n
      while j < total do
        let val : Int64 := xs[j]!
        if h4 : val > h[0]! then
          let mut cur2 : List Int64 := []
          cur2 := cur2 ++ [val]
          let mut m : Nat := 1
          while m < (h).length do
            cur2 := cur2 ++ [h[m]!]
            m := (m + 1)
          h := (heap_siftup_i64 cur2 0)
        j := (j + 1)
      let asc2 : List Int64 := (nsmallest_i64 h n)
      let mut out : List Int64 := []
      let mut k : Nat := (asc2).length
      while k > 0 do
        k := (k - 1)
        out := out ++ [asc2[k]!]
      return out)

def _check_bisect_bounds (xs : List Int64) (x : Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (xs).length
      let l : Nat := (bisect_left_i64 xs x 0 n)
      let r : Nat := (bisect_right_i64 xs x 0 n)
      let left_ok : Bool := (l == 0 || xs[(l - 1)]! < x)
      let left_hi_ok : Bool := (l == n || xs[l]! ≥ x)
      let right_ok : Bool := (r == 0 || xs[(r - 1)]! ≤ x)
      let right_hi_ok : Bool := (r == n || xs[r]! > x)
      return (0 ≤ l && l ≤ r && r ≤ n && left_ok && left_hi_ok && right_ok && right_hi_ok))

def _list_eq_i64 (a : List Int64) (b : List Int64) : Bool :=
  Id.run
    (do
      if h1 : (a).length != (b).length then
        return false
      for i in (List.range (a).length) do
        if h2 : a[i]! != b[i]! then
          return false
      return true)

def _check_bisect_bounds_and_order : Bool :=
  Id.run
    (do
      let xs : List Int64 := [(0 - 10), (0 - 3), 2, 2, 2, 5, 9]
      let empty : List Int64 := []
      return
        ((_check_bisect_bounds empty 0) && (_check_bisect_bounds xs (0 - 20)) && (_check_bisect_bounds xs (0 - 3)) &&
                        (_check_bisect_bounds xs 2) &&
                      (_check_bisect_bounds xs 4) &&
                    (_check_bisect_bounds xs 9) &&
                  (_check_bisect_bounds xs 99) &&
                (bisect_left_i64 xs 2 0 7) == 2 &&
              (bisect_right_i64 xs 2 0 7) == 5 &&
            (bisect_left_i64 xs 2 3 7) == 3 &&
          (bisect_right_i64 xs 2 0 4) == 4))

def _check_bisect_monotonic : Bool :=
  Id.run
    (do
      let xs : List Int64 := [1, 3, 3, 5, 8, 12]
      return
        ((bisect_left_i64 xs 0 0 6) ≤ (bisect_left_i64 xs 3 0 6) &&
                  (bisect_left_i64 xs 3 0 6) ≤ (bisect_left_i64 xs 5 0 6) &&
                (bisect_left_i64 xs 5 0 6) ≤ (bisect_left_i64 xs 20 0 6) &&
              (bisect_right_i64 xs 0 0 6) ≤ (bisect_right_i64 xs 3 0 6) &&
            (bisect_right_i64 xs 3 0 6) ≤ (bisect_right_i64 xs 5 0 6) &&
          (bisect_right_i64 xs 5 0 6) ≤ (bisect_right_i64 xs 20 0 6)))

def _check_heapify_invariant : Bool :=
  Id.run
    (do
      let h0 : List Int64 := (heapify_i64 [])
      let h1 : List Int64 := (heapify_i64 [42])
      let h2 : List Int64 := (heapify_i64 [9, 4, 7, 1, (0 - 3), 8, 2, 1, 0])
      let h3 : List Int64 := (heapify_i64 [5, 5, 5, 5])
      let h4 : List Int64 := (heapify_i64 [10, 9, 8, 7, 6, 5, 4, 3, 2, 1])
      return
        ((is_min_heap_i64 h0) && (is_min_heap_i64 h1) && (is_min_heap_i64 h2) && h2[0]! == (0 - 3) &&
                (h2).length == 9 &&
              (is_min_heap_i64 h3) &&
            (is_min_heap_i64 h4) &&
          h4[0]! == 1))

def _check_heappush_preserves_invariant : Bool :=
  Id.run
    (do
      let mut h : List Int64 := []
      h := (heappush_i64 h 5)
      h := (heappush_i64 h 2)
      h := (heappush_i64 h 8)
      h := (heappush_i64 h (0 - 4))
      h := (heappush_i64 h 1)
      return ((is_min_heap_i64 h) && (h).length == 5 && h[0]! == (0 - 4)))

def _check_heappop_preserves_invariant : Bool :=
  Id.run
    (do
      let h : List Int64 := (heapify_i64 [7, (0 - 2), 4, 1, 9, (0 - 2), 3])
      let r1 : List Int64 := (heappop_i64 h)
      let h1 : List Int64 := (_tail_i64 r1)
      let r2 : List Int64 := (heappop_i64 h1)
      let h2 : List Int64 := (_tail_i64 r2)
      let r3 : List Int64 := (heappop_i64 h2)
      let h3 : List Int64 := (_tail_i64 r3)
      return
        (((heappop_i64 [])).length == 0 && r1[0]! == (0 - 2) && (is_min_heap_i64 h1) && r2[0]! == (0 - 2) &&
                (is_min_heap_i64 h2) &&
              r3[0]! == 1 &&
            (is_min_heap_i64 h3) &&
          (h3).length == 4))

def _check_sift_preserves_invariant : Bool :=
  Id.run
    (do
      let arr : List Int64 := [1, 3, 2, 7, 5, 4, 0]
      let s_down : List Int64 := (heap_siftdown_i64 arr 0 6)
      let arr2 : List Int64 := [10, 3, 2, 7, 5, 4, 6]
      let s_up : List Int64 := (heap_siftup_i64 arr2 0)
      return ((is_min_heap_i64 s_down) && s_down[0]! == 0 && (is_min_heap_i64 s_up) && s_up[0]! == 2))

def _check_nsmallest_nlargest_sorted : Bool :=
  Id.run
    (do
      let xs : List Int64 := [9, (0 - 3), 7, 1, 5, (0 - 3), 12, 4]
      let sm3 : List Int64 := (nsmallest_i64 xs 3)
      let lg3 : List Int64 := (nlargest_i64 xs 3)
      let sm_all : List Int64 := (nsmallest_i64 xs 20)
      let lg_all : List Int64 := (nlargest_i64 xs 20)
      return
        ((is_sorted_asc_i64 sm3) && (_list_eq_i64 sm3 [(0 - 3), (0 - 3), 1]) && (is_sorted_desc_i64 lg3) &&
                      (_list_eq_i64 lg3 [12, 9, 7]) &&
                    (is_sorted_asc_i64 sm_all) &&
                  (is_sorted_desc_i64 lg_all) &&
                (sm_all).length == (xs).length &&
              (lg_all).length == (xs).length &&
            ((nsmallest_i64 xs 0)).length == 0 &&
          ((nlargest_i64 xs 0)).length == 0))

theorem lemma_clamp_nonneg (idx : Nat) (length : Nat) : (clamp_index idx length (by omega)).val ≥ 0 := by omega

theorem lemma_bisect_bounds_and_order : (_check_bisect_bounds_and_order) = true := by native_decide

theorem lemma_bisect_monotonic : (_check_bisect_monotonic) = true := by native_decide

theorem lemma_heapify_invariant : (_check_heapify_invariant) = true := by native_decide

theorem lemma_heappush_preserves_invariant : (_check_heappush_preserves_invariant) = true := by native_decide

theorem lemma_heappop_preserves_invariant : (_check_heappop_preserves_invariant) = true := by native_decide

theorem lemma_sift_preserves_invariant : (_check_sift_preserves_invariant) = true := by native_decide

theorem lemma_nsmallest_nlargest_sorted : (_check_nsmallest_nlargest_sorted) = true := by native_decide

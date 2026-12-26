set_option linter.unusedVariables false

def Capacity :=
  { c : Nat // c > 0 }

def Count :=
  { n : Nat // n ≥ 0 }

def ring_next (idx : Nat) (cap : Nat) (pre : cap > 0) : Nat :=
  Id.run
    (do
      let nxt : Nat := (idx + 1)
      if h1 : nxt < cap then
        return nxt
      return 0)

def ring_prev (idx : Nat) (cap : Nat) (pre : cap > 0) : Nat :=
  Id.run
    (do
      if h1 : idx > 0 then
        return (idx - 1)
      return (cap - 1))

def ring_add (idx : Nat) (delta : Nat) (cap : Nat) (pre : cap > 0 ∧ idx ≥ 0 ∧ delta ≥ 0) : Nat :=
  ((idx + delta) % cap)

def deque_push_len (cur_len : Nat) (maxlen : Nat) (pre : cur_len ≥ 0 ∧ maxlen > 0 ∧ cur_len ≤ maxlen) :
    { r : Nat // (r ≥ 0 ∧ r ≤ maxlen) } :=
  Id.run
    (do
      if h1 : cur_len < maxlen then
        let ret : { r : Nat // (r ≥ 0 ∧ r ≤ maxlen) } :=
          (⟨(cur_len + 1), by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret
      let ret : { r : Nat // (r ≥ 0 ∧ r ≤ maxlen) } :=
        (⟨maxlen, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def deque_pop_len (cur_len : Nat) (pre : cur_len ≥ 0) : { r : Nat // (r ≥ 0 ∧ r ≤ cur_len) } :=
  Id.run
    (do
      if h1 : cur_len == 0 then
        let ret : { r : Nat // (r ≥ 0 ∧ r ≤ cur_len) } :=
          (⟨0, by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret
      else
        let ret : { r : Nat // (r ≥ 0 ∧ r ≤ cur_len) } :=
          (⟨(cur_len - 1), by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret)

def deque_is_full (cur_len : Nat) (maxlen : Nat) : Bool :=
  (maxlen > 0 && cur_len ≥ maxlen)

def list_contains_i64 (items : List Nat) (target : Nat) : Bool :=
  Id.run
    (do
      let mut i : Nat := 0
      let n : Nat := (items).length
      while i < n do
        if h1 : items[i]! == target then
          return true
        i := (i + 1)
      return false)

def count_occurrences_i64 (items : List Nat) (target : Nat) : Nat :=
  Id.run
    (do
      let mut total : Nat := 0
      let mut i : Nat := 0
      let n : Nat := (items).length
      while i < n do
        if h1 : items[i]! == target then
          total := (total + 1)
        i := (i + 1)
      return total)

def unique_keys_i64 (items : List Nat) : List Nat :=
  Id.run
    (do
      let mut keys : List Nat := []
      let mut i : Nat := 0
      let n : Nat := (items).length
      while i < n do
        let val : Nat := items[i]!
        if h1 : !((list_contains_i64 keys val)) then
          keys := keys ++ [val]
        i := (i + 1)
      return keys)

def counter_values_i64 (items : List Nat) (keys : List Nat) : List Nat :=
  Id.run
    (do
      let mut counts : List Nat := []
      let mut i : Nat := 0
      let n : Nat := (keys).length
      while i < n do
        counts := counts ++ [(count_occurrences_i64 items keys[i]!)]
        i := (i + 1)
      return counts)

def most_common_indices (counts : List Nat) (k : Nat) : List Nat :=
  Id.run
    (do
      let n : Nat := (counts).length
      let mut limit : Nat := k
      if h1 : limit > n then
        limit := n
      let mut chosen : List Nat := []
      let mut step : Nat := 0
      while step < limit do
        let mut best_idx : Nat := 0
        let mut best_val : Nat := 0
        let mut found_any : Bool := false
        let mut j : Nat := 0
        while j < n do
          if h2 : !((list_contains_i64 chosen j)) then
            let v : Nat := counts[j]!
            if h3 : (!(found_any) || v > best_val) then
              best_idx := j
              best_val := v
              found_any := true
          j := (j + 1)
        if h4 : found_any then
          chosen := chosen ++ [best_idx]
        step := (step + 1)
      return chosen)

def check_ring_roundtrip : Bool :=
  ((ring_prev (ring_next 0 4 (by omega)) 4 (by omega)) == 0 && (ring_next (ring_prev 0 4 (by omega)) 4 (by omega)) == 0)

def check_deque_bounded : Bool :=
  Id.run
    (do
      let l0 : Nat := 0
      let l1 : Nat := (if l0 < 3 then 1 else 3)
      let l2 : Nat := (if l1 < 3 then (l1 + 1) else 3)
      let l3 : Nat := (if l2 < 3 then (l2 + 1) else 3)
      let l4 : Nat := (if l3 < 3 then (l3 + 1) else 3)
      return (l1 == 1 && l2 == 2 && l3 == 3 && l4 == 3))

def check_counter_and_topk : Bool :=
  Id.run
    (do
      let items : List Nat := [1, 2, 1, 3, 2, 1]
      let keys : List Nat := (unique_keys_i64 items)
      let counts : List Nat := (counter_values_i64 items keys)
      let top : List Nat := (most_common_indices counts 2)
      return
        ((keys).length == 3 && counts[0]! == 3 && counts[1]! == 2 && counts[2]! == 1 && (top).length == 2 &&
            top[0]! == 0 &&
          top[1]! == 1))

theorem lemma_ring_wrap : (((ring_next 3 4 (by omega)) == 0 && (ring_prev 0 4 (by omega)) == 3)) = true := by
  native_decide

theorem lemma_ring_roundtrip : (check_ring_roundtrip) = true := by native_decide

theorem lemma_deque_bounded : (check_deque_bounded) = true := by native_decide

theorem lemma_counter_and_topk : (check_counter_and_topk) = true := by native_decide

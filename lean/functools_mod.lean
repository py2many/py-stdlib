set_option linter.unusedVariables false

def Capacity :=
  { c : Nat // c > 0 }

def lru_find_key (keys : List Nat) (key : Nat) : Nat :=
  Id.run
    (do
      let mut i : Nat := 0
      let n : Nat := (keys).length
      while i < n do
        if h1 : keys[i]! == key then
          return i
        i := (i + 1)
      return n)

def lru_touch (keys : List Nat) (idx : Nat) : List Nat :=
  Id.run
    (do
      let n : Nat := (keys).length
      if h1 : idx ≥ n then
        return keys
      let mut out : List Nat := []
      let mut i : Nat := 0
      while i < n do
        if h2 : i != idx then
          out := out ++ [keys[i]!]
        i := (i + 1)
      out := out ++ [keys[idx]!]
      return out)

def lru_will_evict (keys : List Nat) (key : Nat) (capacity : Nat) : Bool :=
  Id.run
    (do
      if h1 : capacity == 0 then
        return false
      let idx : Nat := (lru_find_key keys key)
      if h2 : idx < (keys).length then
        return false
      return (keys).length ≥ capacity)

def lru_insert (keys : List Nat) (key : Nat) (capacity : Nat) (pre : capacity > 0) : List Nat :=
  Id.run
    (do
      let idx : Nat := (lru_find_key keys key)
      if h1 : idx < (keys).length then
        return (lru_touch keys idx)
      let mut out : List Nat := []
      let mut start : Nat := 0
      if h2 : (keys).length ≥ capacity then
        start := (((keys).length - capacity) + 1)
      let mut i : Nat := start
      while i < (keys).length do
        out := out ++ [keys[i]!]
        i := (i + 1)
      out := out ++ [key]
      return out)

def lru_next_hits (cur_hits : Nat) (found : Bool) : Nat :=
  Id.run
    (do
      if h1 : found then
        return (cur_hits + 1)
      return cur_hits)

def lru_next_misses (cur_misses : Nat) (found : Bool) : Nat :=
  Id.run
    (do
      if h1 : found then
        return cur_misses
      return (cur_misses + 1))

def reduce_sum_i64 (items : List Nat) (init : Nat) : Nat :=
  Id.run
    (do
      let step := (fun acc x => (acc + x))
      let mut acc : Nat := init
      let mut i : Nat := 0
      while i < (items).length do
        acc := (step acc items[i]!)
        i := (i + 1)
      return acc)

def reduce_prod_i64 (items : List Nat) (init : Nat) : Nat :=
  Id.run
    (do
      let step := (fun acc x => (acc * x))
      let mut acc : Nat := init
      let mut i : Nat := 0
      while i < (items).length do
        acc := (step acc items[i]!)
        i := (i + 1)
      return acc)

def reduce_max_i64 (items : List Nat) (init : Nat) : Nat :=
  Id.run
    (do
      let mut acc : Nat := init
      let mut i : Nat := 0
      while i < (items).length do
        if h1 : items[i]! > acc then
          acc := items[i]!
        i := (i + 1)
      return acc)

def check_lru_eviction_order : Bool :=
  Id.run
    (do
      let c0 : List Nat := []
      let c1 : List Nat := (lru_insert c0 1 2 (by omega))
      let c2 : List Nat := (lru_insert c1 2 2 (by omega))
      let ev_hit : Bool := (lru_will_evict c2 1 2)
      let c3 : List Nat := (lru_insert c2 1 2 (by omega))
      let ev_miss : Bool := (lru_will_evict c3 3 2)
      let c4 : List Nat := (lru_insert c3 3 2 (by omega))
      return (!(ev_hit) && ev_miss && (c4).length == 2 && c4[0]! == 1 && c4[1]! == 3))

def check_reduce_ops : Bool :=
  Id.run
    (do
      let xs : List Nat := [1, 2, 3, 4]
      return ((reduce_sum_i64 xs 0) == 10 && (reduce_prod_i64 xs 1) == 24 && (reduce_max_i64 xs 0) == 4))

theorem lemma_lru_eviction_order : (check_lru_eviction_order) = true := by native_decide

theorem lemma_lru_hit_miss_counters :
    (((lru_next_hits 3 true) == 4 && (lru_next_hits 3 false) == 3 && (lru_next_misses 2 false) == 3 &&
        (lru_next_misses 2 true) == 2)) =
      true :=
  by native_decide

theorem lemma_reduce_ops : (check_reduce_ops) = true := by native_decide

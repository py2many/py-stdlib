set_option linter.unusedVariables false

def PosStep :=
  { s : Nat // s > 0 }

def NonNeg :=
  { n : Nat // n ≥ 0 }

def chain_i64 (a : List Nat) (b : List Nat) : List Nat :=
  Id.run
    (do
      let mut out : List Nat := []
      for x in a do
        out := out ++ [x]
      for y in b do
        out := out ++ [y]
      return out)

def islice_len (n : Nat) (start : Nat) (stop : Nat) (step : Nat) (pre : step > 0 ∧ n ≥ 0 ∧ start ≥ 0 ∧ stop ≥ 0) :
    { r : Nat // (r ≥ 0) } :=
  Id.run
    (do
      let end_ : Nat := (if stop ≤ n then stop else n)
      if h1 : start ≥ end_ then
        let ret : { r : Nat // (r ≥ 0) } :=
          (⟨0, by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret
      let span : Nat := (end_ - start)
      let ret : { r : Nat // (r ≥ 0) } :=
        (⟨(((span + step) - 1) / step), by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def islice_i64 (items : List Nat) (start : Nat) (stop : Nat) (step : Nat) : List Nat :=
  Id.run
    (do
      let mut out : List Nat := []
      if h1 : step ≤ 0 then
        return out
      let end_ : Nat := (if stop ≤ (items).length then stop else (items).length)
      let mut idx : Nat := start
      while idx < end_ do
        out := out ++ [items[idx]!]
        idx := (idx + step)
      return out)

def product_count (sizes : List Nat) : Nat :=
  Id.run
    (do
      if h1 : (sizes).length == 0 then
        return 1
      let mut total : Nat := 1
      for sz in sizes do
        total := (total * sz)
      return total)

def product_coords_i64 (sizes : List Nat) (idx : Nat) : List Nat :=
  Id.run
    (do
      let k : Nat := (sizes).length
      let mut rev : List Nat := []
      let mut rem : Nat := idx
      let mut i : Nat := k
      while i > 0 do
        i := (i - 1)
        let sz : Nat := sizes[i]!
        let digit : Nat := (if sz == 0 then 0 else (rem % sz))
        if h1 : sz == 0 then
          rem := rem
        else
          rem := (rem / sz)
        rev := rev ++ [digit]
      return ((List.range (rev).length)).map (fun j => rev[(((rev).length - 1) - j)]!))

def permutations_count (n : Nat) (r : Nat) : Nat :=
  Id.run
    (do
      if h1 : r > n then
        return 0
      let mut total : Nat := 1
      for i in (List.range r) do
        total := (total * (n - i))
      return total)

def combinations_count (n : Nat) (r : Nat) : Nat :=
  Id.run
    (do
      if h1 : r > n then
        return 0
      if h2 : (r == 0 || r == n) then
        return 1
      let mut num : Nat := 1
      let mut den : Nat := 1
      for i in (List.range r) do
        num := (num * (n - i))
        den := (den * (i + 1))
      return (num / den))

def list_has_i64 (items : List Nat) (target : Nat) : Bool :=
  Id.run
    (do
      for v in items do
        if h1 : v == target then
          return true
      return false)

def replace_at_i64 (items : List Nat) (idx : Nat) (val : Nat) : List Nat :=
  ((List.range (items).length)).map (fun i => (if i == idx then val else items[i]!))

def combinations_next_i64 (indices : List Nat) (n : Nat) (r : Nat) : List Nat :=
  Id.run
    (do
      if h1 : (r == 0 || r > n || (indices).length != r) then
        return []
      let mut pos : Nat := r
      let mut found : Bool := false
      while (pos > 0 && !(found)) do
        pos := (pos - 1)
        if h2 : indices[pos]! != ((pos + n) - r) then
          found := true
      if h3 : !(found) then
        return []
      let val_at_pos : Nat := indices[pos]!
      let base : Nat := (val_at_pos + 1)
      let mut out : List Nat := []
      for i in (List.range pos) do
        out := out ++ [indices[i]!]
      for j in (List.range' pos (r - pos)) do
        out := out ++ [(base + (j - pos))]
      return out)

def combinations_i64 (n : Nat) (r : Nat) : List Nat :=
  Id.run
    (do
      let mut out : List Nat := []
      if h1 : (r > n || r == 0) then
        return out
      let mut cur : List Nat := []
      for i in (List.range r) do
        cur := cur ++ [i]
      let total : Nat := (combinations_count n r)
      let mut step : Nat := 0
      while step < total do
        for j in (List.range r) do
          out := out ++ [cur[j]!]
        cur := (combinations_next_i64 cur n r)
        step := (step + 1)
      return out)

def permutations_next_i64 (indices : List Nat) (n : Nat) (r : Nat) : List Nat :=
  Id.run
    (do
      if h1 : (r == 0 || r > n || (indices).length != r) then
        return []
      let mut pos : Nat := r
      let mut found_pos : Bool := false
      let mut next_val : Nat := 0
      while (pos > 0 && !(found_pos)) do
        pos := (pos - 1)
        let used_prefix : List Nat := ((List.range pos)).map (fun p => indices[p]!)
        let prev_at_pos : Nat := indices[pos]!
        let mut cand : Nat := (prev_at_pos + 1)
        while (cand < n && !(found_pos)) do
          if h2 : !((list_has_i64 used_prefix cand)) then
            next_val := cand
            found_pos := true
          cand := (cand + 1)
      if h3 : !(found_pos) then
        return []
      let mut out : List Nat := []
      for i in (List.range pos) do
        out := out ++ [indices[i]!]
      out := out ++ [next_val]
      while (out).length < r do
        let mut c : Nat := 0
        let mut picked : Bool := false
        while (c < n && !(picked)) do
          if h4 : !((list_has_i64 out c)) then
            out := out ++ [c]
            picked := true
          c := (c + 1)
      return out)

def permutations_i64 (n : Nat) (r : Nat) : List Nat :=
  Id.run
    (do
      let mut out : List Nat := []
      if h1 : (r > n || r == 0) then
        return out
      let mut cur : List Nat := []
      for i in (List.range r) do
        cur := cur ++ [i]
      let total : Nat := (permutations_count n r)
      let mut step : Nat := 0
      while step < total do
        for j in (List.range r) do
          out := out ++ [cur[j]!]
        cur := (permutations_next_i64 cur n r)
        step := (step + 1)
      return out)

def groupby_runs_i64 (keys : List Nat) : List Nat :=
  Id.run
    (do
      let mut out : List Nat := []
      let n : Nat := (keys).length
      if h1 : n == 0 then
        return out
      let mut start : Nat := 0
      let mut cur_key : Nat := keys[0]!
      for i in (List.range' 1 (n - 1)) do
        if h2 : keys[i]! != cur_key then
          for v in [cur_key, start, i] do
            out := out ++ [v]
          start := i
          cur_key := keys[i]!
      for v in [cur_key, start, n] do
        out := out ++ [v]
      return out)

def check_chain_len : Bool :=
  Id.run
    (do
      let a : List Nat := [1, 2, 3]
      let b : List Nat := [4, 5]
      let c : List Nat := (chain_i64 a b)
      return ((c).length == ((a).length + (b).length) && c[0]! == 1 && c[4]! == 5))

def check_islice_bounds : Bool :=
  Id.run
    (do
      let xs : List Nat := [0, 1, 2, 3, 4, 5, 6, 7]
      let s : List Nat := (islice_i64 xs 1 7 2)
      return
        ((s).length == (islice_len (xs).length 1 7 2 (by omega)).val && (s).length == 3 && s[0]! == 1 && s[1]! == 3 &&
          s[2]! == 5))

def check_combos_and_perms : Bool :=
  Id.run
    (do
      let c : List Nat := (combinations_i64 4 2)
      let p : List Nat := (permutations_i64 3 2)
      return ((c).length == 12 && (p).length == 12 && c[0]! == 0 && c[1]! == 1 && c[10]! == 2 && c[11]! == 3))

def check_groupby_runs : Bool :=
  Id.run
    (do
      let runs : List Nat := (groupby_runs_i64 [1, 1, 2, 2, 2, 1])
      return
        ((runs).length == 9 && runs[0]! == 1 && runs[1]! == 0 && runs[2]! == 2 && runs[3]! == 2 && runs[4]! == 2 &&
                runs[5]! == 5 &&
              runs[6]! == 1 &&
            runs[7]! == 5 &&
          runs[8]! == 6))

theorem lemma_combinations_4_2 : ((combinations_count 4 2) == 6) = true := by native_decide

theorem lemma_permutations_3_2 : ((permutations_count 3 2) == 6) = true := by native_decide

theorem lemma_product_count : (((product_count [2, 3, 4]) == 24 && (product_count []) == 1)) = true := by native_decide

theorem lemma_chain_len : (check_chain_len) = true := by native_decide

theorem lemma_islice_bounds : (check_islice_bounds) = true := by native_decide

theorem lemma_combos_and_perms : (check_combos_and_perms) = true := by native_decide

theorem lemma_groupby_runs : (check_groupby_runs) = true := by native_decide

set_option linter.unusedVariables false

def NonNeg :=
  { n : Nat // n ≥ 0 }

def _clamp_i (idx : Nat) (lo : Nat) (hi : Nat) : Nat :=
  Id.run
    (do
      if h1 : idx < lo then
        return lo
      if h2 : idx > hi then
        return hi
      return idx)

def find_longest_match_i64 (a : List Int64) (b : List Int64) (alo : Nat) (ahi : Nat) (blo : Nat) (bhi : Nat) :
    List Nat :=
  Id.run
    (do
      let na : Nat := (a).length
      let nb : Nat := (b).length
      let la : Nat := (_clamp_i alo 0 na)
      let ra : Nat := (_clamp_i ahi 0 na)
      let lb : Nat := (_clamp_i blo 0 nb)
      let rb : Nat := (_clamp_i bhi 0 nb)
      let mut best_i : Nat := la
      let mut best_j : Nat := lb
      let mut best_size : Nat := 0
      if h1 : la ≥ ra then
        return [best_i, best_j, best_size]
      if h2 : lb ≥ rb then
        return [best_i, best_j, best_size]
      let mut i : Nat := la
      while i < ra do
        if h3 : (ra - i) ≤ best_size then
          break
        let ai : Int64 := a[i]!
        let mut j : Nat := lb
        while j < rb do
          if h4 : (rb - j) ≤ best_size then
            break
          if h5 : b[j]! == ai then
            let mut k : Nat := 1
            while ((i + k) < ra && (j + k) < rb && a[(i + k)]! == b[(j + k)]!) do
              k := (k + 1)
            if h6 : k > best_size then
              best_i := i
              best_j := j
              best_size := k
          j := (j + 1)
        i := (i + 1)
      return [best_i, best_j, best_size])

def lcs_match_count_i64 (a : List Int64) (b : List Int64) (pre : (a).length ≥ 0 ∧ (b).length ≥ 0) : Nat :=
  Id.run
    (do
      let na : Nat := (a).length
      let nb : Nat := (b).length
      if h1 : na == 0 then
        return 0
      if h2 : nb == 0 then
        return 0
      let mut st_alo : List Nat := [0]
      let mut st_ahi : List Nat := [na]
      let mut st_blo : List Nat := [0]
      let mut st_bhi : List Nat := [nb]
      let mut head : Nat := 0
      let mut total : Nat := 0
      while head < (st_alo).length do
        let alo : Nat := st_alo[head]!
        let ahi : Nat := st_ahi[head]!
        let blo : Nat := st_blo[head]!
        let bhi : Nat := st_bhi[head]!
        head := (head + 1)
        let blk : List Nat := (find_longest_match_i64 a b alo ahi blo bhi)
        let mi : Nat := blk[0]!
        let mj : Nat := blk[1]!
        let mk : Nat := blk[2]!
        if h3 : mk > 0 then
          total := (total + mk)
          if h4 : (alo < mi && blo < mj) then
            st_alo := st_alo ++ [alo]
            st_ahi := st_ahi ++ [mi]
            st_blo := st_blo ++ [blo]
            st_bhi := st_bhi ++ [mj]
          if h5 : ((mi + mk) < ahi && (mj + mk) < bhi) then
            st_alo := st_alo ++ [(mi + mk)]
            st_ahi := st_ahi ++ [ahi]
            st_blo := st_blo ++ [(mj + mk)]
            st_bhi := st_bhi ++ [bhi]
      return total)

def similarity_ratio_num_i64 (match_cnt : Nat) (len_a : Nat) (len_b : Nat)
    (pre : match_cnt ≥ 0 ∧ len_a ≥ 0 ∧ len_b ≥ 0) : { r : Nat // (r ≥ 0) } :=
  Id.run
    (do
      if h1 : match_cnt < 0 then
        let ret : { r : Nat // (r ≥ 0) } :=
          (⟨0, by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret
      let ret : { r : Nat // (r ≥ 0) } :=
        (⟨(2 * match_cnt), by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def edit_distance_i64 (a : List Int64) (b : List Int64) (pre : (a).length ≥ 0 ∧ (b).length ≥ 0) : Nat :=
  Id.run
    (do
      let na : Nat := (a).length
      let nb : Nat := (b).length
      let mut res : Nat := 0
      if h1 : na == 0 then
        res := nb
      else
        if h2 : nb == 0 then
          res := na
        else
          let mut prev : List Nat := []
          let mut j0 : Nat := 0
          while j0 ≤ nb do
            prev := prev ++ [j0]
            j0 := (j0 + 1)
          let mut i : Nat := 1
          while i ≤ na do
            let mut curr : List Nat := [i]
            let ai : Int64 := a[(i - 1)]!
            let mut j : Nat := 1
            while j ≤ nb do
              let del_v : Nat := prev[j]!
              let ins_v : Nat := curr[(j - 1)]!
              let sub_v : Nat := prev[(j - 1)]!
              let mut best : Nat := (del_v + 1)
              let ins_c : Nat := (ins_v + 1)
              let mut sub_c : Nat := sub_v
              if h3 : ai != b[(j - 1)]! then
                sub_c := (sub_v + 1)
              if h4 : ins_c < best then
                best := ins_c
              if h5 : sub_c < best then
                best := sub_c
              curr := curr ++ [best]
              j := (j + 1)
            prev := curr
            i := (i + 1)
          res := prev[nb]!
      return res)

def _triple_eq (t : List Nat) (i : Nat) (j : Nat) (k : Nat) : Bool :=
  Id.run
    (do
      if h1 : (t).length != 3 then
        return false
      return (t[0]! == i && t[1]! == j && t[2]! == k))

def _ratio_bounded (m : Nat) (la : Nat) (lb : Nat) : Bool :=
  Id.run
    (do
      let num : Nat := (similarity_ratio_num_i64 m la lb (by omega)).val
      if h1 : num < 0 then
        return false
      return num ≤ (la + lb))

def check_find_longest_match_cases : Bool :=
  Id.run
    (do
      let c1 : Bool := (_triple_eq (find_longest_match_i64 [97, 98, 99, 100] [98, 99, 100, 101] 0 4 0 4) 1 0 3)
      let c2 : Bool := (_triple_eq (find_longest_match_i64 [97, 98, 97, 98] [98, 97, 98, 97] 0 4 0 4) 0 1 3)
      let c3 : Bool := (_triple_eq (find_longest_match_i64 [] [1, 2, 3] 0 0 0 3) 0 0 0)
      let c4 : Bool := (_triple_eq (find_longest_match_i64 [1, 2] [3, 4] 0 2 0 2) 0 0 0)
      let c5 : Bool := (_triple_eq (find_longest_match_i64 [1, 2, 3, 4, 5] [9, 3, 4, 8] 1 4 1 4) 2 1 2)
      return (c1 && c2 && c3 && c4 && c5))

def check_lcs_and_ratio_cases : Bool :=
  Id.run
    (do
      let a : List Int64 := [1, 2, 3, 4]
      let b : List Int64 := [2, 3, 5, 4]
      let m_ab : Nat := (lcs_match_count_i64 a b (by omega))
      let m_aa : Nat := (lcs_match_count_i64 a a (by omega))
      let m_empty : Nat := (lcs_match_count_i64 a [] (by omega))
      let c1 : Bool := m_ab == 3
      let c2 : Bool := m_aa == 4
      let c3 : Bool := m_empty == 0
      let c4 : Bool := (_ratio_bounded m_ab (a).length (b).length)
      let c5 : Bool := (_ratio_bounded m_aa (a).length (a).length)
      return (c1 && c2 && c3 && c4 && c5))

def check_edit_distance_identity_empty_symmetry : Bool :=
  Id.run
    (do
      let a : List Int64 := [1, 2, 3, 4]
      let b : List Int64 := [1, 9, 3, 5, 4]
      let c1 : Bool := (edit_distance_i64 a a (by omega)) == 0
      let c2 : Bool := (edit_distance_i64 [] [] (by omega)) == 0
      let c3 : Bool := (edit_distance_i64 a [] (by omega)) == (a).length
      let c4 : Bool := (edit_distance_i64 [] b (by omega)) == (b).length
      let c5 : Bool := (edit_distance_i64 a b (by omega)) == (edit_distance_i64 b a (by omega))
      let c6 : Bool := (edit_distance_i64 a b (by omega)) == 2
      return (c1 && c2 && c3 && c4 && c5 && c6))

theorem lemma_find_longest_match_exact : (check_find_longest_match_cases) = true := by native_decide

theorem lemma_lcs_and_ratio_cases : (check_lcs_and_ratio_cases) = true := by native_decide

theorem lemma_similarity_ratio_bounds (m : Nat) (la : Nat) (lb : Nat) (pre : m ≤ la ∧ m ≤ lb) : (2 * m) ≤ (la + lb) :=
  by omega

theorem lemma_edit_distance_identity_empty_symmetry : (check_edit_distance_identity_empty_symmetry) = true := by
  native_decide

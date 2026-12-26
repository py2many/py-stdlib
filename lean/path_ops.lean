set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def NonNeg :=
  { n : Nat // n ≥ 0 }

def _is_slash (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 47 then
        return true
      else
        return false)

def _is_dot (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 46 then
        return true
      else
        return false)

def _is_bang (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 33 then
        return true
      else
        return false)

def _is_dash (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 45 then
        return true
      else
        return false)

def _is_rbracket (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 93 then
        return true
      else
        return false)

def _is_dot_seg (bs : List Int64) (start : Nat) (end_idx : Nat) : Bool :=
  Id.run
    (do
      let seg_len : Nat := (end_idx - start)
      if h1 : seg_len == 1 then
        return (_is_dot bs[start]!)
      else
        return false)

def _is_dotdot_seg (bs : List Int64) (start : Nat) (end_idx : Nat) : Bool :=
  Id.run
    (do
      let seg_len : Nat := (end_idx - start)
      if h1 : seg_len == 2 then
        return ((_is_dot bs[start]!) && (_is_dot bs[(start + 1)]!))
      else
        return false)

def path_sep_cost (has_trailing_slash : Bool) (b_len : Nat) (pre : b_len ≥ 0) : { r : Nat // (r ≥ 0 ∧ r ≤ 1) } :=
  Id.run
    (do
      if h1 : b_len == 0 then
        let ret : { r : Nat // (r ≥ 0 ∧ r ≤ 1) } :=
          (⟨0, by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret
      if h2 : has_trailing_slash then
        let ret : { r : Nat // (r ≥ 0 ∧ r ≤ 1) } :=
          (⟨0, by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret
      let ret : { r : Nat // (r ≥ 0 ∧ r ≤ 1) } :=
        (⟨1, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def path_normalize (bs : List Int64) (pre : (bs).length ≥ 0) : List Int64 :=
  Id.run
    (do
      let n : Nat := (bs).length
      if h1 : n == 0 then
        return [46]
      let is_abs : Bool := (_is_slash bs[0]!)
      let mut raw_starts : List Nat := []
      let mut raw_ends : List Nat := []
      let mut i : Nat := 0
      while i < n do
        while (i < n && (_is_slash bs[i]!)) do
          i := (i + 1)
        if h2 : i ≥ n then
          break
        let start : Nat := i
        while (i < n && !((_is_slash bs[i]!))) do
          i := (i + 1)
        let seg_end : Nat := i
        if h3 : !((_is_dot_seg bs start seg_end)) then
          raw_starts := raw_starts ++ [start]
          raw_ends := raw_ends ++ [seg_end]
      let mut kept_rev : List Nat := []
      let mut skip : Nat := 0
      let mut idx : Nat := (raw_starts).length
      while idx > 0 do
        idx := (idx - 1)
        let rs : Nat := raw_starts[idx]!
        let re : Nat := raw_ends[idx]!
        if h4 : (_is_dotdot_seg bs rs re) then
          skip := (skip + 1)
          continue
        if h5 : skip > 0 then
          skip := (skip - 1)
          continue
        kept_rev := kept_rev ++ [idx]
      let mut out : List Int64 := []
      let mut wrote_any : Bool := false
      if h6 : is_abs then
        out := out ++ [47]
      else
        let mut dd : Nat := 0
        while dd < skip do
          if h7 : wrote_any then
            out := out ++ [47]
          out := out ++ [46]
          out := out ++ [46]
          wrote_any := true
          dd := (dd + 1)
      let mut kr : Nat := (kept_rev).length
      while kr > 0 do
        kr := (kr - 1)
        if h8 : wrote_any then
          out := out ++ [47]
        let sel : Nat := kept_rev[kr]!
        let mut k : Nat := raw_starts[sel]!
        let ke : Nat := raw_ends[sel]!
        while k < ke do
          out := out ++ [bs[k]!]
          k := (k + 1)
        wrote_any := true
      if h9 : (out).length == 0 then
        return [46]
      return out)

def path_join (a : List Int64) (b : List Int64) (pre : (a).length ≥ 0 ∧ (b).length ≥ 0) : List Int64 :=
  Id.run
    (do
      let na : Nat := (a).length
      let nb : Nat := (b).length
      let mut out : List Int64 := []
      if h1 : (nb > 0 && (_is_slash b[0]!)) then
        for x in b do
          out := out ++ [x]
        return out
      if h2 : na == 0 then
        for x2 in b do
          out := out ++ [x2]
        return out
      if h3 : nb == 0 then
        for x0 in a do
          out := out ++ [x0]
        return out
      let mut end_a : Nat := na
      while (end_a > 1 && (_is_slash a[(end_a - 1)]!)) do
        end_a := (end_a - 1)
      let mut i : Nat := 0
      while i < end_a do
        out := out ++ [a[i]!]
        i := (i + 1)
      if h4 : !((_is_slash out[((out).length - 1)]!)) then
        out := out ++ [47]
      for x3 in b do
        out := out ++ [x3]
      return out)

def path_parent (bs : List Int64) (pre : (bs).length ≥ 0) : List Int64 :=
  Id.run
    (do
      let n : Nat := (bs).length
      if h1 : n == 0 then
        return [46]
      let mut end_idx : Nat := n
      while (end_idx > 1 && (_is_slash bs[(end_idx - 1)]!)) do
        end_idx := (end_idx - 1)
      if h2 : end_idx == 1 then
        if h3 : (_is_slash bs[0]!) then
          return [47]
        return [46]
      let mut found_slash : Bool := false
      let mut last_slash : Nat := 0
      let mut i : Nat := 0
      while i < end_idx do
        if h4 : (_is_slash bs[i]!) then
          found_slash := true
          last_slash := i
        i := (i + 1)
      if h5 : !(found_slash) then
        return [46]
      let mut p_end : Nat := last_slash
      while (p_end > 1 && (_is_slash bs[(p_end - 1)]!)) do
        p_end := (p_end - 1)
      if h6 : p_end == 0 then
        return [47]
      let mut out : List Int64 := []
      let mut k : Nat := 0
      while k < p_end do
        out := out ++ [bs[k]!]
        k := (k + 1)
      return out)

def path_basename (bs : List Int64) (pre : (bs).length ≥ 0) : List Int64 :=
  Id.run
    (do
      let n : Nat := (bs).length
      let mut end_idx : Nat := n
      while (end_idx > 0 && (_is_slash bs[(end_idx - 1)]!)) do
        end_idx := (end_idx - 1)
      let mut out : List Int64 := []
      if h1 : end_idx == 0 then
        return out
      let mut found_slash : Bool := false
      let mut last_slash : Nat := 0
      let mut i : Nat := 0
      while i < end_idx do
        if h2 : (_is_slash bs[i]!) then
          found_slash := true
          last_slash := i
        i := (i + 1)
      let mut start : Nat := 0
      if h3 : found_slash then
        start := (last_slash + 1)
      let mut k : Nat := start
      while k < end_idx do
        out := out ++ [bs[k]!]
        k := (k + 1)
      return out)

def _find_class_end_plus1 (pattern : List Int64) (start : Nat) : Nat :=
  Id.run
    (do
      let plen : Nat := (pattern).length
      let mut j : Nat := (start + 1)
      if h1 : j ≥ plen then
        return 0
      if h2 : (_is_bang pattern[j]!) then
        j := (j + 1)
      if h3 : (j < plen && (_is_rbracket pattern[j]!)) then
        j := (j + 1)
      while j < plen do
        if h4 : (_is_rbracket pattern[j]!) then
          return (j + 1)
        j := (j + 1)
      return 0)

def _match_char_class (pattern : List Int64) (start : Nat) (close_idx : Nat) (ch : Int64) : Bool :=
  Id.run
    (do
      let mut negated : Bool := false
      let mut j : Nat := (start + 1)
      if h1 : j < close_idx then
        negated := (_is_bang pattern[j]!)
        if h2 : negated then
          j := (j + 1)
      let mut matched : Bool := false
      while j < close_idx do
        let c1 : Int64 := pattern[j]!
        if h3 : ((j + 2) < close_idx && (_is_dash pattern[(j + 1)]!)) then
          let c2 : Int64 := pattern[(j + 2)]!
          if h4 : (ch ≥ c1 && ch ≤ c2) then
            matched := true
          j := (j + 3)
          continue
        if h5 : ch == c1 then
          matched := true
        j := (j + 1)
      if h6 : negated then
        return !(matched)
      return matched)

def _glob_kind (pb : Int64) : Nat :=
  Id.run
    (do
      if h1 : pb == 42 then
        return 1
      else
        if h2 : pb == 63 then
          return 2
        else
          if h3 : pb == 91 then
            return 3
          else
            return 0)

def _glob_step_star (prev : List Bool) (tlen : Nat) : List Bool :=
  Id.run
    (do
      let mut curr : List Bool := [prev[0]!]
      let mut tj : Nat := 1
      while tj ≤ tlen do
        curr := curr ++ [(prev[tj]! || curr[(tj - 1)]!)]
        tj := (tj + 1)
      return curr)

def _glob_step_any (prev : List Bool) (tlen : Nat) : List Bool :=
  Id.run
    (do
      let mut curr : List Bool := [false]
      let mut tj : Nat := 1
      while tj ≤ tlen do
        curr := curr ++ [prev[(tj - 1)]!]
        tj := (tj + 1)
      return curr)

def _glob_step_class (prev : List Bool) (pattern : List Int64) (pi : Nat) (close_idx : Nat) (text : List Int64)
    (tlen : Nat) : List Bool :=
  Id.run
    (do
      let mut curr : List Bool := [false]
      let mut tj : Nat := 1
      while tj ≤ tlen do
        let pv : Bool := prev[(tj - 1)]!
        let mut hit : Bool := false
        if h1 : pv then
          hit := (_match_char_class pattern pi close_idx text[(tj - 1)]!)
        curr := curr ++ [hit]
        tj := (tj + 1)
      return curr)

def _glob_step_lit (prev : List Bool) (pb : Int64) (text : List Int64) (tlen : Nat) : List Bool :=
  Id.run
    (do
      let mut curr : List Bool := [false]
      let mut tj : Nat := 1
      while tj ≤ tlen do
        let pv : Bool := prev[(tj - 1)]!
        let mut hit : Bool := false
        if h1 : pv then
          hit := text[(tj - 1)]! == pb
        curr := curr ++ [hit]
        tj := (tj + 1)
      return curr)

def _glob_step (prev : List Bool) (pb_kind : Nat) (pb : Int64) (pattern : List Int64) (pi : Nat) (close_p1 : Nat)
    (text : List Int64) (tlen : Nat) : List Bool :=
  Id.run
    (do
      if h1 : pb_kind == 1 then
        return (_glob_step_star prev tlen)
      else
        if h2 : pb_kind == 2 then
          return (_glob_step_any prev tlen)
        else
          if h3 : pb_kind == 3 then
            return (_glob_step_class prev pattern pi (close_p1 - 1) text tlen)
          else
            return (_glob_step_lit prev pb text tlen))

def glob_match (pattern : List Int64) (text : List Int64) (pre : (pattern).length ≥ 0 ∧ (text).length ≥ 0) : Bool :=
  Id.run
    (do
      let plen : Nat := (pattern).length
      let tlen : Nat := (text).length
      let mut prev : List Bool := [true]
      let mut ti : Nat := 0
      while ti < tlen do
        prev := prev ++ [false]
        ti := (ti + 1)
      let mut pi : Nat := 0
      while pi < plen do
        let pb : Int64 := pattern[pi]!
        let pb_kind : Nat := (_glob_kind pb)
        let mut close_p1 : Nat := 0
        let mut eff_kind : Nat := pb_kind
        if h1 : pb_kind == 3 then
          close_p1 := (_find_class_end_plus1 pattern pi)
          if h2 : close_p1 == 0 then
            eff_kind := 0
        prev := (_glob_step prev eff_kind pb pattern pi close_p1 text tlen)
        let mut step : Nat := 1
        if h3 : eff_kind == 3 then
          step := (close_p1 - pi)
        pi := (pi + step)
      return prev[tlen]!)

def _bytes_eq (a : List Int64) (b : List Int64) : Bool :=
  Id.run
    (do
      if h1 : (a).length != (b).length then
        return false
      let mut i : Nat := 0
      let n : Nat := (a).length
      while i < n do
        if h2 : a[i]! != b[i]! then
          return false
        i := (i + 1)
      return true)

def check_path_normalize_cases : Bool :=
  Id.run
    (do
      let c1 : Bool :=
        (_bytes_eq (path_normalize [97, 47, 47, 98, 47, 46, 47, 99, 47, 46, 46, 47, 100] (by omega))
          [97, 47, 98, 47, 100])
      let c2 : Bool := (_bytes_eq (path_normalize [47, 97, 47, 47, 98, 47, 46, 46, 47, 99] (by omega)) [47, 97, 47, 99])
      let c3 : Bool := (_bytes_eq (path_normalize [47, 46, 46] (by omega)) [47])
      let c4 : Bool := (_bytes_eq (path_normalize [97, 47, 46, 46] (by omega)) [46])
      let c5 : Bool := (_bytes_eq (path_normalize [97, 47, 46, 46, 47, 46, 46, 47, 98] (by omega)) [46, 46, 47, 98])
      let c6 : Bool := (_bytes_eq (path_normalize [] (by omega)) [46])
      return (c1 && c2 && c3 && c4 && c5 && c6))

def check_path_join_cases : Bool :=
  Id.run
    (do
      let c1 : Bool := (_bytes_eq (path_join [97] [98] (by omega)) [97, 47, 98])
      let c2 : Bool := (_bytes_eq (path_join [97, 47] [98] (by omega)) [97, 47, 98])
      let c3 : Bool := (_bytes_eq (path_join [47, 97] [47, 98] (by omega)) [47, 98])
      let c4 : Bool := (_bytes_eq (path_join [47] [97] (by omega)) [47, 97])
      let c5 : Bool := (_bytes_eq (path_join [] [98] (by omega)) [98])
      return (c1 && c2 && c3 && c4 && c5))

def check_path_parent_basename_cases : Bool :=
  Id.run
    (do
      let c1 : Bool := (_bytes_eq (path_parent [47, 97, 47, 98] (by omega)) [47, 97])
      let c2 : Bool := (_bytes_eq (path_parent [47, 97] (by omega)) [47])
      let c3 : Bool := (_bytes_eq (path_parent [97, 47, 98] (by omega)) [97])
      let c4 : Bool := (_bytes_eq (path_parent [97] (by omega)) [46])
      let c5 : Bool := (_bytes_eq (path_basename [47, 97, 47, 98, 47] (by omega)) [98])
      let c6 : Bool := (_bytes_eq (path_basename [47] (by omega)) [])
      let c7 : Bool := (_bytes_eq (path_basename [97] (by omega)) [97])
      return (c1 && c2 && c3 && c4 && c5 && c6 && c7))

def check_glob_match_cases : Bool :=
  Id.run
    (do
      let c1 : Bool := (glob_match [42, 46, 112, 121] [102, 111, 111, 46, 112, 121] (by omega))
      let c2 : Bool := !((glob_match [42, 46, 112, 121] [102, 111, 111, 46, 114, 115] (by omega)))
      let c3 : Bool :=
        (glob_match [116, 101, 115, 116, 95, 63, 46, 112, 121] [116, 101, 115, 116, 95, 49, 46, 112, 121] (by omega))
      let c4 : Bool :=
        !((glob_match [116, 101, 115, 116, 95, 63, 46, 112, 121] [116, 101, 115, 116, 95, 49, 50, 46, 112, 121]
            (by omega)))
      let c5 : Bool :=
        (glob_match [91, 97, 45, 99, 93, 42, 46, 116, 120, 116] [98, 97, 114, 46, 116, 120, 116] (by omega))
      let c6 : Bool :=
        !((glob_match [91, 97, 45, 99, 93, 42, 46, 116, 120, 116] [100, 111, 103, 46, 116, 120, 116] (by omega)))
      let c7 : Bool := (glob_match [91, 33, 97, 93, 98] [99, 98] (by omega))
      let c8 : Bool := !((glob_match [91, 33, 97, 93, 98] [97, 98] (by omega)))
      return (c1 && c2 && c3 && c4 && c5 && c6 && c7 && c8))

theorem lemma_path_normalize : (check_path_normalize_cases) = true := by native_decide

theorem lemma_path_join : (check_path_join_cases) = true := by native_decide

theorem lemma_path_parent_basename : (check_path_parent_basename_cases) = true := by native_decide

theorem lemma_glob_match : (check_glob_match_cases) = true := by native_decide

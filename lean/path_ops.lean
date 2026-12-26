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
        else
          if h5 : skip > 0 then
            skip := (skip - 1)
          else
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
      if h1 : nb > 0 then
        if h2 : (_is_slash b[0]!) then
          let mut j : Nat := 0
          while j < nb do
            out := out ++ [b[j]!]
            j := (j + 1)
          return out
      if h3 : na == 0 then
        let mut j2 : Nat := 0
        while j2 < nb do
          out := out ++ [b[j2]!]
          j2 := (j2 + 1)
        return out
      if h4 : nb == 0 then
        let mut i0 : Nat := 0
        while i0 < na do
          out := out ++ [a[i0]!]
          i0 := (i0 + 1)
        return out
      let mut end_a : Nat := na
      while (end_a > 1 && (_is_slash a[(end_a - 1)]!)) do
        end_a := (end_a - 1)
      let mut i : Nat := 0
      while i < end_a do
        out := out ++ [a[i]!]
        i := (i + 1)
      if h5 : !((_is_slash out[((out).length - 1)]!)) then
        out := out ++ [47]
      let mut j3 : Nat := 0
      while j3 < nb do
        out := out ++ [b[j3]!]
        j3 := (j3 + 1)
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
      let p_bang : Int64 := pattern[j]!
      let skip_bang : Nat := (if p_bang == 33 then 1 else 0)
      j := (j + skip_bang)
      if h2 : j < plen then
        let p_close : Int64 := pattern[j]!
        let skip_close : Nat := (if p_close == 93 then 1 else 0)
        j := (j + skip_close)
      while j < plen do
        let p_cur : Int64 := pattern[j]!
        if h3 : p_cur == 93 then
          return (j + 1)
        else
          j := (j + 1)
      return 0)

def _match_char_class (pattern : List Int64) (start : Nat) (close_idx : Nat) (ch : Int64) : Bool :=
  Id.run
    (do
      let mut negated : Bool := false
      let mut j : Nat := (start + 1)
      if h1 : j < close_idx then
        let p_neg : Int64 := pattern[j]!
        if h2 : p_neg == 33 then
          negated := true
        else
          negated := false
        if h3 : negated then
          j := (j + 1)
      let mut matched : Bool := false
      while j < close_idx do
        let c1 : Int64 := pattern[j]!
        if h4 : (j + 2) < close_idx then
          let p_dash : Int64 := pattern[(j + 1)]!
          let is_range : Bool := (if p_dash == 45 then true else false)
          if h5 : is_range then
            let c2 : Int64 := pattern[(j + 2)]!
            if h6 : (ch ≥ c1 && ch ≤ c2) then
              matched := true
            j := (j + 3)
          else
            if h7 : ch == c1 then
              matched := true
            j := (j + 1)
        else
          if h8 : ch == c1 then
            matched := true
          j := (j + 1)
      if h9 : negated then
        return !(matched)
      return matched)

def glob_match (pattern : List Int64) (text : List Int64) (pre : (pattern).length ≥ 0 ∧ (text).length ≥ 0) : Bool :=
  Id.run
    (do
      let plen : Nat := (pattern).length
      let tlen : Nat := (text).length
      let eq_b := (fun a b => a == b)
      let mut prev : List Bool := [true]
      let mut ti : Nat := 0
      while ti < tlen do
        prev := prev ++ [false]
        ti := (ti + 1)
      let mut pi : Nat := 0
      while pi < plen do
        let pb : Int64 := pattern[pi]!
        let mut curr : List Bool := []
        let pb_kind : Nat := (if pb == 42 then 1 else (if pb == 63 then 2 else (if pb == 91 then 3 else 0)))
        if h1 : pb_kind == 1 then
          let p0 : Bool := prev[0]!
          curr := curr ++ [p0]
          let mut tj : Nat := 1
          while tj ≤ tlen do
            let pv : Bool := prev[tj]!
            let cv : Bool := curr[(tj - 1)]!
            if h2 : pv then
              curr := curr ++ [true]
            else
              curr := curr ++ [cv]
            tj := (tj + 1)
          pi := (pi + 1)
        else
          if h3 : pb_kind == 2 then
            curr := curr ++ [false]
            let mut tj2 : Nat := 1
            while tj2 ≤ tlen do
              let pv2 : Bool := prev[(tj2 - 1)]!
              curr := curr ++ [pv2]
              tj2 := (tj2 + 1)
            pi := (pi + 1)
          else
            let close_p1 : Nat := (if pb_kind == 3 then (_find_class_end_plus1 pattern pi) else 0)
            if h4 : close_p1 > 0 then
              let close_idx : Nat := (close_p1 - 1)
              curr := curr ++ [false]
              let mut tj3 : Nat := 1
              while tj3 ≤ tlen do
                let pv3 : Bool := prev[(tj3 - 1)]!
                if h5 : pv3 then
                  curr := curr ++ [(_match_char_class pattern pi close_idx text[(tj3 - 1)]!)]
                else
                  curr := curr ++ [false]
                tj3 := (tj3 + 1)
              pi := close_p1
            else
              curr := curr ++ [false]
              let mut tj4 : Nat := 1
              while tj4 ≤ tlen do
                let pv4 : Bool := prev[(tj4 - 1)]!
                if h6 : pv4 then
                  curr := curr ++ [(eq_b text[(tj4 - 1)]! pb)]
                else
                  curr := curr ++ [false]
                tj4 := (tj4 + 1)
              pi := (pi + 1)
        prev := curr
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
      if h1 : (!(c1) || !(c2) || !(c3)) then
        return false
      if h2 : (!(c4) || !(c5) || !(c6)) then
        return false
      return true)

def check_path_join_cases : Bool :=
  Id.run
    (do
      let c1 : Bool := (_bytes_eq (path_join [97] [98] (by omega)) [97, 47, 98])
      let c2 : Bool := (_bytes_eq (path_join [97, 47] [98] (by omega)) [97, 47, 98])
      let c3 : Bool := (_bytes_eq (path_join [47, 97] [47, 98] (by omega)) [47, 98])
      let c4 : Bool := (_bytes_eq (path_join [47] [97] (by omega)) [47, 97])
      let c5 : Bool := (_bytes_eq (path_join [] [98] (by omega)) [98])
      if h1 : (!(c1) || !(c2) || !(c3)) then
        return false
      if h2 : (!(c4) || !(c5)) then
        return false
      return true)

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
      if h1 : (!(c1) || !(c2) || !(c3) || !(c4)) then
        return false
      if h2 : (!(c5) || !(c6) || !(c7)) then
        return false
      return true)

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
      if h1 : (!(c1) || !(c2) || !(c3) || !(c4)) then
        return false
      if h2 : (!(c5) || !(c6) || !(c7) || !(c8)) then
        return false
      return true)

theorem lemma_path_normalize : (check_path_normalize_cases) = true := by native_decide

theorem lemma_path_join : (check_path_join_cases) = true := by native_decide

theorem lemma_path_parent_basename : (check_path_parent_basename_cases) = true := by native_decide

theorem lemma_glob_match : (check_glob_match_cases) = true := by native_decide

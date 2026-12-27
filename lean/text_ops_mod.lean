set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def NonNeg :=
  { n : Nat // n ≥ 0 }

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

def _is_single_quote (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 39 then
        return true
      else
        return false)

def _is_space_or_tab (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 32 then
        return true
      else
        if h2 : b == 9 then
          return true
        else
          return false)

def _is_newline (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 10 then
        return true
      else
        return false)

def _is_ascii_ws (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 32 then
        return true
      else
        if h2 : b == 9 then
          return true
        else
          if h3 : b == 10 then
            return true
          else
            if h4 : b == 11 then
              return true
            else
              if h5 : b == 12 then
                return true
              else
                if h6 : b == 13 then
                  return true
                else
                  return false)

def is_ascii_lower (b : Int64) : Bool :=
  (b ≥ 97 && b ≤ 122)

def is_ascii_upper (b : Int64) : Bool :=
  (b ≥ 65 && b ≤ 90)

def is_ascii_digit_b (b : Int64) : Bool :=
  (b ≥ 48 && b ≤ 57)

def is_ascii_ident_start (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : (is_ascii_lower b) then
        return true
      if h2 : (is_ascii_upper b) then
        return true
      return b == 95)

def is_ascii_ident_cont (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : (is_ascii_ident_start b) then
        return true
      return (is_ascii_digit_b b))

def _to_ascii_upper (b : Int64) : Int64 :=
  Id.run
    (do
      if h1 : (is_ascii_lower b) then
        return (b - 32)
      return b)

def _to_ascii_lower (b : Int64) : Int64 :=
  Id.run
    (do
      if h1 : (is_ascii_upper b) then
        return (b + 32)
      return b)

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

def _fnmatch_kind (pb : Int64) : Nat :=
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

def _fnmatch_step_star (prev : List Bool) (tlen : Nat) : List Bool :=
  Id.run
    (do
      let mut curr : List Bool := [prev[0]!]
      let mut tj : Nat := 1
      while tj ≤ tlen do
        curr := curr ++ [(prev[tj]! || curr[(tj - 1)]!)]
        tj := (tj + 1)
      return curr)

def _fnmatch_step_any (prev : List Bool) (tlen : Nat) : List Bool :=
  Id.run
    (do
      let mut curr : List Bool := [false]
      let mut tj : Nat := 1
      while tj ≤ tlen do
        curr := curr ++ [prev[(tj - 1)]!]
        tj := (tj + 1)
      return curr)

def _fnmatch_step_class (prev : List Bool) (pattern : List Int64) (pi : Nat) (close_idx : Nat) (text : List Int64)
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

def _fnmatch_step_lit (prev : List Bool) (pb : Int64) (text : List Int64) (tlen : Nat) : List Bool :=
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

def _fnmatch_step (prev : List Bool) (pb_kind : Nat) (pb : Int64) (pattern : List Int64) (pi : Nat) (close_p1 : Nat)
    (text : List Int64) (tlen : Nat) : List Bool :=
  Id.run
    (do
      if h1 : pb_kind == 1 then
        return (_fnmatch_step_star prev tlen)
      else
        if h2 : pb_kind == 2 then
          return (_fnmatch_step_any prev tlen)
        else
          if h3 : pb_kind == 3 then
            return (_fnmatch_step_class prev pattern pi (close_p1 - 1) text tlen)
          else
            return (_fnmatch_step_lit prev pb text tlen))

def fnmatch_bytes (pattern : List Int64) (text : List Int64) (pre : (pattern).length ≥ 0 ∧ (text).length ≥ 0) : Bool :=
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
        let pb_kind : Nat := (_fnmatch_kind pb)
        let mut close_p1 : Nat := 0
        let mut eff_kind : Nat := pb_kind
        if h1 : pb_kind == 3 then
          close_p1 := (_find_class_end_plus1 pattern pi)
          if h2 : close_p1 == 0 then
            eff_kind := 0
        prev := (_fnmatch_step prev eff_kind pb pattern pi close_p1 text tlen)
        let mut step : Nat := 1
        if h3 : eff_kind == 3 then
          step := (close_p1 - pi)
        pi := (pi + step)
      return prev[tlen]!)

def _is_shlex_safe_punct (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 64 then
        return true
      else
        if h2 : b == 37 then
          return true
        else
          if h3 : b == 43 then
            return true
          else
            if h4 : b == 61 then
              return true
            else
              if h5 : b == 58 then
                return true
              else
                if h6 : b == 44 then
                  return true
                else
                  if h7 : b == 46 then
                    return true
                  else
                    if h8 : b == 47 then
                      return true
                    else
                      if h9 : b == 45 then
                        return true
                      else
                        return false)

def is_shlex_safe_byte (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : (is_ascii_ident_cont b) then
        return true
      return (_is_shlex_safe_punct b))

def shlex_needs_quote (bs : List Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (bs).length
      if h1 : n == 0 then
        return true
      let mut i : Nat := 0
      while i < n do
        if h2 : !((is_shlex_safe_byte bs[i]!)) then
          return true
        i := (i + 1)
      return false)

def shlex_quote_bytes (bs : List Int64) : List Int64 :=
  Id.run
    (do
      let n : Nat := (bs).length
      if h1 : n == 0 then
        return [39, 39]
      let mut out : List Int64 := []
      if h2 : !((shlex_needs_quote bs)) then
        let mut i0 : Nat := 0
        while i0 < n do
          out := out ++ [bs[i0]!]
          i0 := (i0 + 1)
        return out
      out := out ++ [39]
      let mut i : Nat := 0
      while i < n do
        let ch : Int64 := bs[i]!
        if h3 : (_is_single_quote ch) then
          out := out ++ [39]
          out := out ++ [34]
          out := out ++ [39]
          out := out ++ [34]
          out := out ++ [39]
        else
          out := out ++ [ch]
        i := (i + 1)
      out := out ++ [39]
      return out)

def dedent_min_indent_bytes (bs : List Int64) (pre : (bs).length ≥ 0) : { r : Nat // (r ≥ 0 ∧ r ≤ (bs).length) } :=
  Id.run
    (do
      let n : Nat := (bs).length
      let mut has_margin : Bool := false
      let mut m_start : Nat := 0
      let mut m_len : Nat := 0
      let mut i : Nat := 0
      while i < n do
        let line_start : Nat := i
        while (i < n && (_is_space_or_tab bs[i]!)) do
          i := (i + 1)
        let ind_len : Nat := (i - line_start)
        let mut is_blank : Bool := true
        if h1 : i < n then
          is_blank := (_is_newline bs[i]!)
        while (i < n && !((_is_newline bs[i]!))) do
          i := (i + 1)
        if h2 : i < n then
          i := (i + 1)
        if h3 : is_blank then
          continue
        if h4 : !(has_margin) then
          has_margin := true
          m_start := line_start
          m_len := ind_len
        else
          let mut lim : Nat := m_len
          if h5 : ind_len < lim then
            lim := ind_len
          let mut k : Nat := 0
          while (k < lim && bs[(m_start + k)]! == bs[(line_start + k)]!) do
            k := (k + 1)
          m_len := k
      if h6 : m_len > n then
        let ret : { r : Nat // (r ≥ 0 ∧ r ≤ (bs).length) } :=
          (⟨n, by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret
      else
        let ret : { r : Nat // (r ≥ 0 ∧ r ≤ (bs).length) } :=
          (⟨m_len, by
            (try simp_all) <;>
              (first
                | omega
                | decide
                | grind)⟩);
        return ret)

def capwords_bytes (bs : List Int64) : List Int64 :=
  Id.run
    (do
      let n : Nat := (bs).length
      let mut out : List Int64 := []
      let mut i : Nat := 0
      let mut wrote_word : Bool := false
      while i < n do
        while (i < n && (_is_ascii_ws bs[i]!)) do
          i := (i + 1)
        if h1 : i ≥ n then
          break
        if h2 : wrote_word then
          out := out ++ [32]
        out := out ++ [(_to_ascii_upper bs[i]!)]
        i := (i + 1)
        while (i < n && !((_is_ascii_ws bs[i]!))) do
          out := out ++ [(_to_ascii_lower bs[i]!)]
          i := (i + 1)
        wrote_word := true
      return out)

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

def _check_shlex_quoted_safe (bs : List Int64) : Bool :=
  Id.run
    (do
      let q : List Int64 := (shlex_quote_bytes bs)
      let nq : Nat := (q).length
      if h1 : nq == 0 then
        return false
      if h2 : !((shlex_needs_quote bs)) then
        return (_bytes_eq q bs)
      return ((_is_single_quote q[0]!) && (_is_single_quote q[(nq - 1)]!)))

def check_fnmatch_star_qmark : Bool :=
  Id.run
    (do
      let c1 : Bool := (fnmatch_bytes [42, 46, 112, 121] [102, 111, 111, 46, 112, 121] (by omega))
      let c2 : Bool := !((fnmatch_bytes [42, 46, 112, 121] [102, 111, 111, 46, 114, 115] (by omega)))
      let c3 : Bool := (fnmatch_bytes [97, 63, 99] [97, 98, 99] (by omega))
      let c4 : Bool := !((fnmatch_bytes [97, 63, 99] [97, 99] (by omega)))
      let c5 : Bool := !((fnmatch_bytes [97, 63, 99] [97, 98, 98, 99] (by omega)))
      let c6 : Bool := (fnmatch_bytes [42] [] (by omega))
      return (c1 && c2 && c3 && c4 && c5 && c6))

def check_fnmatch_char_classes : Bool :=
  Id.run
    (do
      let c1 : Bool := (fnmatch_bytes [91, 97, 45, 122, 93] [109] (by omega))
      let c2 : Bool := !((fnmatch_bytes [91, 97, 45, 122, 93] [53] (by omega)))
      let c3 : Bool := (fnmatch_bytes [91, 33, 48, 45, 57, 93] [120] (by omega))
      let c4 : Bool := !((fnmatch_bytes [91, 33, 48, 45, 57, 93] [55] (by omega)))
      let c5 : Bool := (fnmatch_bytes [91, 93, 93] [93] (by omega))
      let c6 : Bool := (fnmatch_bytes [91, 33, 93, 93] [97] (by omega))
      let c7 : Bool := !((fnmatch_bytes [91, 33, 93, 93] [93] (by omega)))
      let c8 : Bool := (fnmatch_bytes [91, 97] [91, 97] (by omega))
      return (c1 && c2 && c3 && c4 && c5 && c6 && c7 && c8))

def check_shlex_needs_quote : Bool :=
  Id.run
    (do
      let c1 : Bool := (shlex_needs_quote [])
      let c2 : Bool := !((shlex_needs_quote [97, 98, 99, 95, 49, 50, 51, 47, 102, 111, 111, 46, 112, 121]))
      let c3 : Bool := (shlex_needs_quote [97, 32, 98])
      let c4 : Bool := (shlex_needs_quote [97, 59, 98])
      let c5 : Bool := !((shlex_needs_quote [64, 37, 43, 61, 58, 44, 46, 47, 45]))
      return (c1 && c2 && c3 && c4 && c5))

def check_shlex_quote_safety : Bool :=
  Id.run
    (do
      let c1 : Bool := (_bytes_eq (shlex_quote_bytes []) [39, 39])
      let c2 : Bool := (_bytes_eq (shlex_quote_bytes [97, 98, 99]) [97, 98, 99])
      let c3 : Bool := (_bytes_eq (shlex_quote_bytes [97, 32, 98]) [39, 97, 32, 98, 39])
      let c4 : Bool := (_bytes_eq (shlex_quote_bytes [97, 39, 98]) [39, 97, 39, 34, 39, 34, 39, 98, 39])
      let c5 : Bool := (_check_shlex_quoted_safe [])
      let c6 : Bool := (_check_shlex_quoted_safe [97, 32, 98])
      let c7 : Bool := (_check_shlex_quoted_safe [97, 39, 98])
      return (c1 && c2 && c3 && c4 && c5 && c6 && c7))

def check_capwords_cases : Bool :=
  Id.run
    (do
      let c1 : Bool :=
        (_bytes_eq (capwords_bytes [32, 32, 104, 101, 108, 108, 111, 32, 32, 32, 119, 79, 82, 76, 68, 9, 33])
          [72, 101, 108, 108, 111, 32, 87, 111, 114, 108, 100, 32, 33])
      let c2 : Bool := (_bytes_eq (capwords_bytes []) [])
      let c3 : Bool := (_bytes_eq (capwords_bytes [32, 32, 32, 9, 10, 32, 32]) [])
      let c4 : Bool := (_bytes_eq (capwords_bytes [97]) [65])
      return (c1 && c2 && c3 && c4))

def check_dedent_margin_cases : Bool :=
  Id.run
    (do
      let c1 : Bool :=
        (dedent_min_indent_bytes [32, 32, 97, 10, 32, 32, 32, 32, 98, 10, 32, 32, 10, 32, 32, 32, 99] (by omega)).val ==
          2
      let c2 : Bool := (dedent_min_indent_bytes [32, 9, 97, 10, 32, 32, 98] (by omega)).val == 1
      let c3 : Bool := (dedent_min_indent_bytes [32, 97, 10, 9, 98] (by omega)).val == 0
      let c4 : Bool := (dedent_min_indent_bytes [] (by omega)).val == 0
      return (c1 && c2 && c3 && c4))

theorem lemma_fnmatch_star_qmark : (check_fnmatch_star_qmark) = true := by native_decide

theorem lemma_fnmatch_char_classes : (check_fnmatch_char_classes) = true := by native_decide

theorem lemma_shlex_needs_quote : (check_shlex_needs_quote) = true := by native_decide

theorem lemma_shlex_quote_safety : (check_shlex_quote_safety) = true := by native_decide

theorem lemma_capwords_bytes : (check_capwords_cases) = true := by native_decide

theorem lemma_dedent_margin : (check_dedent_margin_cases) = true := by native_decide

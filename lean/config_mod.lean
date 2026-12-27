set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def QuoteStyle :=
  { q : Nat // 0 ≤ q ∧ q ≤ 3 }

def mask_byte (x : UInt64) : UInt64 :=
  (x &&& 255)

def _bytes_eq (a : List UInt64) (b : List UInt64) : Bool :=
  Id.run
    (do
      if h1 : (a).length != (b).length then
        return false
      for i in (List.range (a).length) do
        if h2 : a[i]! != b[i]! then
          return false
      return true)

def _contains_u64 (xs : List UInt64) (target : UInt64) : Bool :=
  Id.run
    (do
      for i in (List.range (xs).length) do
        if h1 : xs[i]! == target then
          return true
      return false)

def csv_needs_quoting (field_bytes : List UInt64) (delim : UInt64) (quote : UInt64) (term_bytes : List UInt64) : Bool :=
  Id.run
    (do
      let has_quote : Bool := quote < 256
      for i in (List.range (field_bytes).length) do
        let c : UInt64 := (mask_byte field_bytes[i]!)
        if h1 : c == delim then
          return true
        if h2 : (has_quote && c == quote) then
          return true
        if h3 : (_contains_u64 term_bytes c) then
          return true
      return false)

def _csv_escape_none (field_bytes : List UInt64) (delim : UInt64) (quote : UInt64) (escape : UInt64)
    (term_bytes : List UInt64) : List UInt64 :=
  Id.run
    (do
      let has_quote : Bool := quote < 256
      let has_escape : Bool := escape < 256
      if h1 : !(has_escape) then
        if h2 : (csv_needs_quoting field_bytes delim quote term_bytes) then
          return [2]
        let mut out_plain : List UInt64 := [0]
        for i in (List.range (field_bytes).length) do
          out_plain := out_plain ++ [(mask_byte field_bytes[i]!)]
        return out_plain
      let mut out : List UInt64 := [0]
      for i in (List.range (field_bytes).length) do
        let c : UInt64 := (mask_byte field_bytes[i]!)
        let mut is_special : Bool := (c == escape || c == delim)
        if h3 : (!(is_special) && has_quote && c == quote) then
          is_special := true
        if h4 : (!(is_special) && (_contains_u64 term_bytes c)) then
          is_special := true
        if h5 : is_special then
          out := out ++ [(mask_byte escape)]
        out := out ++ [c]
      return out)

def csv_escape_field_bytes (field_bytes : List UInt64) (delim : UInt64) (quote : UInt64) (escape : UInt64)
    (doublequote : Bool) (quoting : UInt64) (is_numeric : Bool) (term_bytes : List UInt64) : List UInt64 :=
  Id.run
    (do
      let has_quote : Bool := quote < 256
      let has_escape : Bool := escape < 256
      if h1 : quoting == 3 then
        return (_csv_escape_none field_bytes delim quote escape term_bytes)
      let mut needs_q : Bool := false
      if h2 : quoting == 1 then
        if h3 : !(has_quote) then
          return [3]
        needs_q := true
      else
        if h4 : quoting == 0 then
          if h5 : (has_quote && (csv_needs_quoting field_bytes delim quote term_bytes)) then
            needs_q := true
        else
          if h6 : quoting == 2 then
            if h7 : !(has_quote) then
              return [3]
            if h8 : !(is_numeric) then
              needs_q := true
            else
              if h9 : (csv_needs_quoting field_bytes delim quote term_bytes) then
                needs_q := true
      if h10 : !(needs_q) then
        let mut out_plain : List UInt64 := [0]
        for i in (List.range (field_bytes).length) do
          out_plain := out_plain ++ [(mask_byte field_bytes[i]!)]
        return out_plain
      let qc : UInt64 := (mask_byte quote)
      let ec : UInt64 := (mask_byte escape)
      let mut out : List UInt64 := [0, qc]
      if h11 : doublequote then
        for i in (List.range (field_bytes).length) do
          let c : UInt64 := (mask_byte field_bytes[i]!)
          if h12 : c == qc then
            out := out ++ [qc]
          out := out ++ [c]
      else
        if h13 : has_escape then
          for i in (List.range (field_bytes).length) do
            let c2 : UInt64 := (mask_byte field_bytes[i]!)
            if h14 : (c2 == ec || c2 == qc) then
              out := out ++ [ec]
            out := out ++ [c2]
        else
          for i in (List.range (field_bytes).length) do
            let c3 : UInt64 := (mask_byte field_bytes[i]!)
            if h15 : c3 == qc then
              return [4]
            out := out ++ [c3]
      out := out ++ [qc]
      return out)

def ini_is_ws (b : UInt64) : Bool :=
  Id.run
    (do
      let c : UInt64 := (mask_byte b)
      if h1 : c == 32 then
        return true
      else
        if h2 : c == 9 then
          return true
        else
          if h3 : c == 13 then
            return true
          else
            if h4 : c == 10 then
              return true
            else
              if h5 : c == 11 then
                return true
              else
                if h6 : c == 12 then
                  return true
                else
                  return false)

def ini_classify_line (line_bytes : List UInt64) : UInt64 :=
  Id.run
    (do
      let n : Nat := (line_bytes).length
      let mut first_non_ws : Nat := n
      for i in (List.range n) do
        if h1 : !((ini_is_ws line_bytes[i]!)) then
          first_non_ws := i
          break
      let mut res : UInt64 := 4
      if h2 : first_non_ws ≥ n then
        res := 0
      else
        let ch : UInt64 := (mask_byte line_bytes[first_non_ws]!)
        if h3 : (ch == 35 || ch == 59) then
          res := 1
        else
          if h4 : first_non_ws > 0 then
            res := 2
          else
            if h5 : ch == 91 then
              res := 3
      return res)

def _u32_max : UInt64 :=
  Id.run
    (do
      let hi : UInt64 := 65535
      let lo : UInt64 := 65535
      return ((hi <<< 16) ||| lo))

def ini_split_kv_pos (line_bytes : List UInt64) : UInt64 :=
  Id.run
    (do
      let n : Nat := (line_bytes).length
      let mut i : Nat := 0
      let mut pos : UInt64 := 0
      let mut res : UInt64 := _u32_max
      let mut found : Bool := false
      while (i < n && !(found)) do
        let ch : UInt64 := (mask_byte line_bytes[i]!)
        if h1 : (ch == 61 || ch == 58) then
          res := pos
          found := true
        i := (i + 1)
        pos := (pos + 1)
      return res)

def toml_is_bare_key_byte (b : UInt64) : Bool :=
  Id.run
    (do
      let c : UInt64 := (mask_byte b)
      if h1 : (c ≥ 65 && c ≤ 90) then
        return true
      if h2 : (c ≥ 97 && c ≤ 122) then
        return true
      if h3 : (c ≥ 48 && c ≤ 57) then
        return true
      if h4 : (c == 45 || c == 95) then
        return true
      return false)

def toml_is_bare_key (data : List UInt64) : Bool :=
  Id.run
    (do
      if h1 : (data).length == 0 then
        return false
      for i in (List.range (data).length) do
        if h2 : !((toml_is_bare_key_byte data[i]!)) then
          return false
      return true)

def toml_unescape_basic_char (b : UInt64) : UInt64 :=
  Id.run
    (do
      let c : UInt64 := (mask_byte b)
      let res : UInt64 :=
        (if c == 98 then 8
        else
          (if c == 116 then 9
          else
            (if c == 110 then 10
            else
              (if c == 102 then 12
              else (if c == 114 then 13 else (if c == 34 then 34 else (if c == 92 then 92 else 256)))))))
      return res)

theorem lemma_csv_needs_quoting :
    (((csv_needs_quoting [97, 44, 98] 44 34 [13, 10]) && (csv_needs_quoting [97, 34, 98] 44 34 [13, 10]) &&
          (csv_needs_quoting [97, 10, 98] 44 34 [13, 10]) &&
        !((csv_needs_quoting [97, 98, 99] 44 34 [13, 10])))) =
      true :=
  by native_decide

def _check_csv_escape_minimal_and_all : Bool :=
  Id.run
    (do
      let r_plain : List UInt64 := (csv_escape_field_bytes [97, 98, 99] 44 34 256 true 0 false [13, 10])
      let r_comma : List UInt64 := (csv_escape_field_bytes [97, 44, 98] 44 34 256 true 0 false [13, 10])
      let r_dq : List UInt64 := (csv_escape_field_bytes [97, 34, 98] 44 34 256 true 0 false [13, 10])
      let r_num : List UInt64 := (csv_escape_field_bytes [52, 50] 44 34 256 true 2 true [13, 10])
      let r_all : List UInt64 := (csv_escape_field_bytes [104, 105] 44 34 256 true 1 true [13, 10])
      return
        ((_bytes_eq r_plain [0, 97, 98, 99]) && (_bytes_eq r_comma [0, 34, 97, 44, 98, 34]) &&
              (_bytes_eq r_dq [0, 34, 97, 34, 34, 98, 34]) &&
            (_bytes_eq r_num [0, 52, 50]) &&
          (_bytes_eq r_all [0, 34, 104, 105, 34])))

def _check_csv_escape_none_and_errors : Bool :=
  Id.run
    (do
      let r_esc : List UInt64 := (csv_escape_field_bytes [97, 44, 98] 44 34 92 true 3 false [13, 10])
      let r_err2 : List UInt64 := (csv_escape_field_bytes [97, 44, 98] 44 34 256 true 3 false [13, 10])
      let r_err3 : List UInt64 := (csv_escape_field_bytes [97] 44 256 256 true 1 false [13, 10])
      let r_err4 : List UInt64 := (csv_escape_field_bytes [97, 34, 98] 44 34 256 false 1 false [13, 10])
      return
        ((_bytes_eq r_esc [0, 97, 92, 44, 98]) && (_bytes_eq r_err2 [2]) && (_bytes_eq r_err3 [3]) &&
          (_bytes_eq r_err4 [4])))

theorem lemma_csv_escape_minimal_and_all : (_check_csv_escape_minimal_and_all) = true := by native_decide

theorem lemma_csv_escape_none_and_errors : (_check_csv_escape_none_and_errors) = true := by native_decide

theorem lemma_ini_classify_lines :
    (((ini_classify_line [32, 9]) == 0 && (ini_classify_line [32, 35, 97]) == 1 && (ini_classify_line [59, 98]) == 1 &&
            (ini_classify_line [32, 97, 98]) == 2 &&
          (ini_classify_line [91, 97, 93]) == 3 &&
        (ini_classify_line [107, 61, 118]) == 4)) =
      true :=
  by native_decide

theorem lemma_ini_split_kv_pos :
    (((ini_split_kv_pos [107, 61, 118]) == 1 && (ini_split_kv_pos [107, 58, 118]) == 1 &&
        (ini_split_kv_pos [97, 98, 99]) == _u32_max)) =
      true :=
  by native_decide

theorem lemma_toml_bare_key_and_escape :
    (((toml_is_bare_key [97, 95, 48, 45, 90]) && !((toml_is_bare_key [])) && !((toml_is_bare_key [97, 46, 98])) &&
                        !((toml_is_bare_key [97, 32, 98])) &&
                      (toml_unescape_basic_char 110) == 10 &&
                    (toml_unescape_basic_char 116) == 9 &&
                  (toml_unescape_basic_char 114) == 13 &&
                (toml_unescape_basic_char 98) == 8 &&
              (toml_unescape_basic_char 102) == 12 &&
            (toml_unescape_basic_char 34) == 34 &&
          (toml_unescape_basic_char 92) == 92 &&
        (toml_unescape_basic_char 120) == 256)) =
      true :=
  by native_decide

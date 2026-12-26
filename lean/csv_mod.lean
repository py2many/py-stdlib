set_option linter.unusedVariables false

def QuoteStyle :=
  { q : Nat // 0 ≤ q ∧ q ≤ 3 }

def FieldLimit :=
  { n : Nat // n > 0 }

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def csv_is_ws (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 32 then
        return true
      else
        if h2 : b == 9 then
          return true
        else
          if h3 : b == 13 then
            return true
          else
            if h4 : b == 10 then
              return true
            else
              if h5 : b == 11 then
                return true
              else
                if h6 : b == 12 then
                  return true
                else
                  return false)

def _contains_code (xs : List Int64) (target : Int64) : Bool :=
  Id.run
    (do
      for x in xs do
        if h1 : x == target then
          return true
      return false)

def csv_needs_quote (field_bytes : List Int64) (delim : Int64) (quote : Int64) (lineterminator_bytes : List Int64) :
    Bool :=
  Id.run
    (do
      for c in field_bytes do
        if h1 : c == delim then
          return true
        if h2 : (quote ≥ 0 && c == quote) then
          return true
        if h3 : (_contains_code lineterminator_bytes c) then
          return true
      return false)

def _list_len_i64 (xs : List Int64) : Int64 :=
  Id.run
    (do
      let mut total : Int64 := 0
      let one : Int64 := 1
      for _x in xs do
        total := (total + one)
      return total)

def _flush_field (out : List Int64) (field : List Int64) (flen : Int64) : List Int64 :=
  Id.run
    (do
      let mut res : List Int64 := []
      for x in out do
        res := res ++ [x]
      res := res ++ [flen]
      for y in field do
        res := res ++ [y]
      return res)

def _err_result (code : Int64) (detail : Int64) : List Int64 :=
  [code, detail]

def _quote_enabled (quoting : Int64) : Bool :=
  Id.run
    (do
      if h1 : quoting == 3 then
        return false
      else
        return true)

def _esc_without_quote (quoting : Int64) (has_quote : Bool) : Bool :=
  Id.run
    (do
      if h1 : quoting == 3 then
        return true
      else
        return !(has_quote))

def _end_error_code (state : Nat) : Int64 :=
  Id.run
    (do
      if h1 : state == 2 then
        return 4
      else
        if h2 : state == 4 then
          return 5
        else
          return 0)

def _csv_start_action (ch : Int64) (delim : Int64) (quote : Int64) (escape : Int64) (has_quote : Bool)
    (has_escape : Bool) (quote_enabled : Bool) (skipinitialspace : Bool) : Nat :=
  Id.run
    (do
      if h1 : (skipinitialspace && (csv_is_ws ch)) then
        return 5
      if h2 : (has_quote && quote_enabled && ch == quote) then
        return 2
      if h3 : (has_escape && ch == escape) then
        return 3
      if h4 : ch == delim then
        return 4
      return 1)

def _csv_in_field_action (ch : Int64) (delim : Int64) (escape : Int64) (has_escape : Bool) (esc_without_quote : Bool) :
    Nat :=
  Id.run
    (do
      if h1 : (has_escape && ch == escape && esc_without_quote) then
        return 3
      if h2 : ch == delim then
        return 4
      return 0)

def _csv_quoted_action (ch : Int64) (is_dq : Bool) (quote : Int64) (escape : Int64) (has_quote : Bool)
    (has_escape : Bool) : Nat :=
  Id.run
    (do
      if h1 : (has_escape && ch == escape) then
        return 3
      if h2 : is_dq then
        return 6
      if h3 : (has_quote && ch == quote) then
        return 7
      return 0)

def _csv_after_quote_action (ch : Int64) (delim : Int64) (strict : Bool) : Nat :=
  Id.run
    (do
      if h1 : ch == delim then
        return 4
      if h2 : (csv_is_ws ch) then
        return 5
      if h3 : strict then
        return 8
      return 9)

def _csv_step_action (state : Nat) (ch : Int64) (is_dq : Bool) (delim : Int64) (quote : Int64) (escape : Int64)
    (has_quote : Bool) (has_escape : Bool) (quote_enabled : Bool) (esc_without_quote : Bool) (skipinitialspace : Bool)
    (strict : Bool) : Nat :=
  Id.run
    (do
      if h1 : state == 0 then
        return (_csv_start_action ch delim quote escape has_quote has_escape quote_enabled skipinitialspace)
      else
        if h2 : state == 1 then
          return (_csv_in_field_action ch delim escape has_escape esc_without_quote)
        else
          if h3 : state == 2 then
            return (_csv_quoted_action ch is_dq quote escape has_quote has_escape)
          else
            if h4 : state == 3 then
              return (_csv_after_quote_action ch delim strict)
            else
              return 10)

def _is_doublequote_at (line_bytes : List Int64) (idx : Nat) (quote : Int64) (has_quote : Bool) (doublequote : Bool) :
    Bool :=
  Id.run
    (do
      if h1 : (!(has_quote) || !(doublequote)) then
        return false
      if h2 : line_bytes[idx]! != quote then
        return false
      if h3 : (idx + 1) ≥ (line_bytes).length then
        return false
      return line_bytes[(idx + 1)]! == quote)

def csv_parse_row (line_bytes : List Int64) (delim : Int64) (quote : Int64) (escape : Int64) (doublequote : Bool)
    (skipinitialspace : Bool) (quoting : Int64) (strict : Bool) (field_limit : Int64) : List Int64 :=
  Id.run
    (do
      let none_val : Int64 := (0 - 1)
      let has_quote : Bool := quote != none_val
      let has_escape : Bool := escape != none_val
      let quote_enabled : Bool := (_quote_enabled quoting)
      let esc_without_quote : Bool := (_esc_without_quote quoting has_quote)
      let len_row : Nat := (line_bytes).length
      let row_len_i64 : Int64 := (_list_len_i64 line_bytes)
      if h1 : row_len_i64 > field_limit then
        return (_err_result 1 field_limit)
      let mut state : Nat := 0
      let mut prev_state : Nat := 1
      let mut out : List Int64 := [0]
      let mut cur : List Int64 := []
      let mut cur_start : Nat := 0
      let mut cur_len : Int64 := 0
      let mut idx : Nat := 0
      while idx < len_row do
        let ch : Int64 := line_bytes[idx]!
        if h2 : state == 0 then
          cur_start := (cur).length
          cur_len := 0
        let is_dq : Bool := (_is_doublequote_at line_bytes idx quote has_quote doublequote)
        let action : Nat :=
          (_csv_step_action state ch is_dq delim quote escape has_quote has_escape quote_enabled esc_without_quote
            skipinitialspace strict)
        if h3 : action == 8 then
          return (_err_result 2 quote)
        if h4 : action == 9 then
          return (_err_result 3 ch)
        if h5 : action == 5 then
          idx := (idx + 1)
          continue
        if h6 : action == 0 then
          cur := cur ++ [ch]
          cur_len := (cur_len + 1)
        if h7 : action == 1 then
          cur := cur ++ [ch]
          cur_len := (cur_len + 1)
          state := 1
          prev_state := 1
        if h8 : action == 2 then
          state := 2
          prev_state := 2
        if h9 : action == 3 then
          prev_state := state
          state := 4
        if h10 : action == 6 then
          cur := cur ++ [quote]
          cur_len := (cur_len + 1)
        if h11 : action == 7 then
          state := 3
        if h12 : action == 10 then
          cur := cur ++ [ch]
          cur_len := (cur_len + 1)
          state := prev_state
        if h13 : action == 4 then
          out := out ++ [cur_len]
          let mut fj : Nat := cur_start
          while fj < (cur).length do
            let f_elem : Int64 := cur[fj]!
            out := out ++ [f_elem]
            fj := (fj + 1)
          if h14 : cur_len > field_limit then
            return (_err_result 1 field_limit)
          cur_start := (cur).length
          cur_len := 0
          state := 0
        if h15 : cur_len > field_limit then
          return (_err_result 1 field_limit)
        let step : Nat := (if action == 6 then 2 else 1)
        idx := (idx + step)
      let end_err : Int64 := (_end_error_code state)
      if h16 : end_err == 5 then
        return (_err_result 5 0)
      if h17 : end_err == 4 then
        if h18 : strict then
          return (_err_result 4 0)
        let ends_with_esc : Bool := (has_escape && len_row > 0 && line_bytes[(len_row - 1)]! == escape)
        if h19 : !(ends_with_esc) then
          return (_err_result 4 0)
      out := out ++ [cur_len]
      let mut tj : Nat := cur_start
      while tj < (cur).length do
        let tail_elem : Int64 := cur[tj]!
        out := out ++ [tail_elem]
        tj := (tj + 1)
      if h20 : cur_len > field_limit then
        return (_err_result 1 field_limit)
      return out)

def _list_eq (a : List Int64) (b : List Int64) : Bool :=
  Id.run
    (do
      if h1 : (a).length != (b).length then
        return false
      let mut i : Nat := 0
      while i < (a).length do
        if h2 : a[i]! != b[i]! then
          return false
        i := (i + 1)
      return true)

def check_basic_row : Bool :=
  Id.run
    (do
      let res : List Int64 := (csv_parse_row [97, 44, 98, 44, 99] 44 34 (0 - 1) true false 0 false 1024)
      return (_list_eq res [0, 1, 97, 1, 98, 1, 99]))

def check_quoted_delim_and_doublequote : Bool :=
  Id.run
    (do
      let row : List Int64 := [34, 97, 44, 98, 34, 44, 34, 99, 34, 34, 100, 34]
      let res : List Int64 := (csv_parse_row row 44 34 (0 - 1) true false 0 false 1024)
      let expected : List Int64 := [0, 3, 97, 44, 98, 3, 99, 34, 100]
      return (_list_eq res expected))

def check_skipinitialspace : Bool :=
  Id.run
    (do
      let row : List Int64 := [97, 44, 32, 98, 44, 32, 32, 99]
      let res : List Int64 := (csv_parse_row row 44 34 (0 - 1) true true 0 false 1024)
      return (_list_eq res [0, 1, 97, 1, 98, 1, 99]))

def check_quote_none_escapechar : Bool :=
  Id.run
    (do
      let row : List Int64 := [97, 44, 98, 92, 44, 99, 44, 100]
      let res : List Int64 := (csv_parse_row row 44 34 92 true false 3 false 1024)
      return (_list_eq res [0, 1, 97, 3, 98, 44, 99, 1, 100]))

def check_unclosed_quote_and_field_limit : Bool :=
  Id.run
    (do
      let r1 : List Int64 := (csv_parse_row [97, 44, 34, 98] 44 34 (0 - 1) true false 0 false 1024)
      let r2 : List Int64 := (csv_parse_row [34, 97, 98, 99, 100, 34] 44 34 (0 - 1) true false 0 false 3)
      let r3 : List Int64 := (csv_parse_row [34, 97, 34, 98] 44 34 (0 - 1) true false 0 true 1024)
      if h1 : ((r1).length == 0 || (r2).length == 0 || (r3).length == 0) then
        return false
      return (r1[0]! == 4 && r2[0]! == 1 && r3[0]! == 2))

theorem lemma_csv_basic_row : (check_basic_row) = true := by native_decide

theorem lemma_csv_quoted_delim_and_doublequote : (check_quoted_delim_and_doublequote) = true := by native_decide

theorem lemma_csv_skipinitialspace : (check_skipinitialspace) = true := by native_decide

theorem lemma_csv_quote_none_escapechar : (check_quote_none_escapechar) = true := by native_decide

theorem lemma_csv_errors : (check_unclosed_quote_and_field_limit) = true := by native_decide

theorem lemma_csv_needs_quote :
    (((csv_needs_quote [97, 44, 98] 44 34 [13, 10]) && !((csv_needs_quote [97, 98, 99] 44 34 [13, 10])))) = true := by
  native_decide

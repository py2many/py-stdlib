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
      let n : Nat := (xs).length
      let mut i : Nat := 0
      while i < n do
        if h1 : xs[i]! == target then
          return true
        i := (i + 1)
      return false)

def csv_needs_quote (field_bytes : List Int64) (delim : Int64) (quote : Int64) (lineterminator_bytes : List Int64) :
    Bool :=
  Id.run
    (do
      let n : Nat := (field_bytes).length
      let mut i : Nat := 0
      while i < n do
        let c : Int64 := field_bytes[i]!
        if h1 : c == delim then
          return true
        if h2 : (quote ≥ 0 && c == quote) then
          return true
        if h3 : (_contains_code lineterminator_bytes c) then
          return true
        i := (i + 1)
      return false)

def _list_len_i64 (xs : List Int64) : Int64 :=
  Id.run
    (do
      let mut total : Int64 := 0
      let one : Int64 := 1
      let mut i : Nat := 0
      let n : Nat := (xs).length
      while i < n do
        total := (total + one)
        i := (i + 1)
      return total)

def _flush_field (out : List Int64) (field : List Int64) (flen : Int64) : List Int64 :=
  Id.run
    (do
      let mut res : List Int64 := []
      let mut i : Nat := 0
      let olen : Nat := (out).length
      while i < olen do
        res := res ++ [out[i]!]
        i := (i + 1)
      res := res ++ [flen]
      let mut j : Nat := 0
      let n : Nat := (field).length
      while j < n do
        res := res ++ [field[j]!]
        j := (j + 1)
      return res)

def _err_result (code : Int64) (detail : Int64) : List Int64 :=
  Id.run
    (do
      let mut res : List Int64 := []
      res := res ++ [code]
      res := res ++ [detail]
      return res)

def csv_parse_row (line_bytes : List Int64) (delim : Int64) (quote : Int64) (escape : Int64) (doublequote : Bool)
    (skipinitialspace : Bool) (quoting : Int64) (strict : Bool) (field_limit : Int64) : List Int64 :=
  Id.run
    (do
      let none_val : Int64 := (0 - 1)
      let has_quote : Bool := quote != none_val
      let has_escape : Bool := escape != none_val
      let quote_enabled : Bool := (if quoting == 3 then false else true)
      let esc_without_quote : Bool := (if quoting == 3 then true else !(has_quote))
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
      let mut fj : Nat := 0
      while idx < len_row do
        let ch : Int64 := line_bytes[idx]!
        let mut do_flush : Bool := false
        let mut step : Nat := 1
        if h2 : state == 0 then
          cur_start := (cur).length
          cur_len := 0
          if h3 : (skipinitialspace && (csv_is_ws ch)) then
            idx := (idx + 1)
            continue
          if h4 : (has_quote && ch == quote) then
            if h5 : quoting == 3 then
              if h6 : (has_escape && ch == escape) then
                prev_state := 1
                state := 4
              else
                if h7 : ch == delim then
                  do_flush := true
                else
                  cur := cur ++ [ch]
                  cur_len := (cur_len + 1)
                  state := 1
                  prev_state := 1
            else
              if h8 : quote_enabled then
                state := 2
                prev_state := 2
          else
            if h9 : (has_escape && ch == escape) then
              prev_state := 1
              state := 4
            else
              if h10 : ch == delim then
                do_flush := true
              else
                cur := cur ++ [ch]
                cur_len := (cur_len + 1)
                state := 1
                prev_state := 1
        else
          if h11 : state == 1 then
            let mut is_esc_in_field : Bool := false
            if h12 : (has_escape && ch == escape) then
              is_esc_in_field := esc_without_quote
            if h13 : is_esc_in_field then
              prev_state := 1
              state := 4
            else
              if h14 : ch == delim then
                do_flush := true
              else
                cur := cur ++ [ch]
                cur_len := (cur_len + 1)
          else
            if h15 : state == 2 then
              if h16 : (has_escape && ch == escape) then
                prev_state := 2
                state := 4
              else
                let mut is_dq : Bool := false
                if h17 : (has_quote && ch == quote) then
                  if h18 : (doublequote && (idx + 1) < len_row) then
                    if h19 : line_bytes[(idx + 1)]! == quote then
                      is_dq := true
                if h20 : is_dq then
                  cur := cur ++ [quote]
                  cur_len := cur_len + 1
                  step := 2
                else
                  if h21 : (has_quote && ch == quote) then
                    state := 3
                  else
                    cur := cur ++ [ch]
                    cur_len := (cur_len + 1)
            else
              if h22 : state == 3 then
                if h23 : ch == delim then
                  do_flush := true
                else
                  if h24 : (csv_is_ws ch) then
                    step := 1
                  else
                    if h25 : strict then
                      return (_err_result 2 quote)
                    return (_err_result 3 ch)
              else
                cur := cur ++ [ch]
                cur_len := (cur_len + 1)
                state := prev_state
        if h26 : do_flush then
          out := out ++ [cur_len]
          fj := cur_start
          while fj < (cur).length do
            let f_elem : Int64 := cur[fj]!
            out := out ++ [f_elem]
            fj := (fj + 1)
          if h27 : cur_len > field_limit then
            return (_err_result 1 field_limit)
          cur_start := (cur).length
          cur_len := 0
          state := 0
        if h28 : cur_len > field_limit then
          return (_err_result 1 field_limit)
        idx := (idx + step)
      let end_err : Int64 := (if state == 2 then 4 else (if state == 4 then 5 else 0))
      if h29 : end_err == 4 then
        if h30 : strict then
          return (_err_result 4 0)
        let mut ends_with_esc : Bool := false
        if h31 : (has_escape && len_row > 0) then
          if h32 : line_bytes[(len_row - 1)]! == escape then
            ends_with_esc := true
        if h33 : !(ends_with_esc) then
          return (_err_result 4 0)
      else
        if h34 : end_err == 5 then
          return (_err_result 5 0)
        else
          pure ()
      out := out ++ [cur_len]
      fj := cur_start
      while fj < (cur).length do
        let tail_elem : Int64 := cur[fj]!
        out := out ++ [tail_elem]
        fj := (fj + 1)
      if h35 : cur_len > field_limit then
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
      if h1 : (r1).length == 0 then
        return false
      if h2 : (r2).length == 0 then
        return false
      if h3 : (r3).length == 0 then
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

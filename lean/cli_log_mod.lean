set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def LogLevel :=
  { lv : Nat // 0 ≤ lv ∧ lv ≤ 50 }

def TokenKind :=
  { k : Nat // 0 ≤ k ∧ k ≤ 3 }

def _is_slash (b : Int64) : Bool :=
  b == 47

def _is_dot (b : Int64) : Bool :=
  b == 46

def _is_dash (b : Int64) : Bool :=
  b == 45

def _to_upper (b : Int64) : Int64 :=
  Id.run
    (do
      if h1 : (b ≥ 97 && b ≤ 122) then
        return (b - 32)
      return b)

def log_should_emit (record_level : Int64) (effective_level : Int64) : Bool :=
  Id.run
    (do
      if h1 : effective_level ≤ 0 then
        return record_level ≥ 0
      return record_level ≥ effective_level)

def log_effective_level (own_level : Int64) (parent_level : Int64) : Int64 :=
  Id.run
    (do
      if h1 : own_level != 0 then
        return own_level
      return parent_level)

def _ascii_eq_ci (xs : List Int64) (ys : List Int64) : Bool :=
  Id.run
    (do
      if h1 : (xs).length != (ys).length then
        return false
      let n : Nat := (xs).length
      let mut i : Nat := 0
      while i < n do
        if h2 : (_to_upper xs[i]!) != (_to_upper ys[i]!) then
          return false
        i := (i + 1)
      return true)

def log_parse_level (name : List Int64) : Int64 :=
  Id.run
    (do
      let mut r : Int64 := 0
      r := (r - 1)
      if h1 : (_ascii_eq_ci name [78, 79, 84, 83, 69, 84]) then
        r := 0
      else
        if h2 : (_ascii_eq_ci name [68, 69, 66, 85, 71]) then
          r := 10
        else
          if h3 : (_ascii_eq_ci name [73, 78, 70, 79]) then
            r := 20
          else
            if h4 : (_ascii_eq_ci name [87, 65, 82, 78, 73, 78, 71]) then
              r := 30
            else
              if h5 : (_ascii_eq_ci name [87, 65, 82, 78]) then
                r := 30
              else
                if h6 : (_ascii_eq_ci name [69, 82, 82, 79, 82]) then
                  r := 40
                else
                  if h7 : (_ascii_eq_ci name [67, 82, 73, 84, 73, 67, 65, 76]) then
                    r := 50
                  else
                    if h8 : (_ascii_eq_ci name [70, 65, 84, 65, 76]) then
                      r := 50
      return r)

def cli_classify_token (tok : List Int64) : Int64 :=
  Id.run
    (do
      let mut r : Int64 := 0
      let n : Nat := (tok).length
      if h1 : (n ≥ 2 && (_is_dash tok[0]!)) then
        if h2 : (_is_dash tok[1]!) then
          if h3 : n == 2 then
            r := 3
          else
            r := 2
        else
          r := 1
      return r)

def path_splitext_idx (path : List Int64) : Nat :=
  Id.run
    (do
      let n : Nat := (path).length
      let mut has_sep : Bool := false
      let mut has_dot : Bool := false
      let mut sep_idx : Nat := 0
      let mut dot_idx : Nat := 0
      let mut i : Nat := 0
      while i < n do
        let ch : Int64 := path[i]!
        if h1 : (_is_slash ch) then
          has_sep := true
          sep_idx := i
        else
          if h2 : (_is_dot ch) then
            has_dot := true
            dot_idx := i
        i := (i + 1)
      if h3 : (has_dot && (!(has_sep) || dot_idx > sep_idx)) then
        let mut filename_idx : Nat := 0
        if h4 : has_sep then
          filename_idx := (sep_idx + 1)
        while filename_idx < dot_idx do
          if h5 : !((_is_dot path[filename_idx]!)) then
            return dot_idx
          filename_idx := (filename_idx + 1)
      return n)

def check_path_splitext_idx : Bool :=
  Id.run
    (do
      let c0 : Bool := (path_splitext_idx []) == 0
      let c1 : Bool := (path_splitext_idx [102, 111, 111, 46, 112, 121]) == 3
      let c2 : Bool := (path_splitext_idx [46, 98, 97, 115, 104, 114, 99]) == 7
      let c3 : Bool := (path_splitext_idx [46, 46, 98, 97, 115, 104, 114, 99]) == 8
      let c4 : Bool := (path_splitext_idx [46, 102, 111, 111, 46, 98, 97, 114]) == 4
      let c5 : Bool := (path_splitext_idx [47, 97, 46, 98, 47, 99]) == 6
      let c6 : Bool := (path_splitext_idx [47, 97, 46, 98, 47, 46, 99]) == 7
      let c7 : Bool := (path_splitext_idx [47, 97, 46, 98, 47, 46, 99, 46, 100]) == 7
      let c8 : Bool := (path_splitext_idx [97, 47, 98, 47, 99, 46]) == 5
      let c9 : Bool := (path_splitext_idx [97, 47, 98, 47, 46, 46]) == 6
      return (c0 && c1 && c2 && c3 && c4 && c5 && c6 && c7 && c8 && c9))

def check_log_should_emit : Bool :=
  Id.run
    (do
      let c1 : Bool := (log_should_emit 20 20)
      let c2 : Bool := (log_should_emit 30 20)
      let c3 : Bool := !((log_should_emit 10 20))
      let c4 : Bool := (log_should_emit 10 0)
      let c5 : Bool := (log_should_emit 50 40)
      let c6 : Bool := !((log_should_emit 30 40))
      let e1 : Bool := (log_effective_level 0 30) == 30
      let e2 : Bool := (log_effective_level 10 30) == 10
      let p1 : Bool := (log_parse_level [100, 101, 98, 117, 103]) == 10
      let p2 : Bool := (log_parse_level [73, 78, 70, 79]) == 20
      let p3 : Bool := (log_parse_level [87, 65, 82, 78, 73, 78, 71]) == 30
      let p4 : Bool := (log_parse_level [69, 82, 82, 79, 82]) == 40
      let p5 : Bool := (log_parse_level [67, 82, 73, 84, 73, 67, 65, 76]) == 50
      let mut neg1 : Int64 := 0
      neg1 := (neg1 - 1)
      let p6 : Bool := (log_parse_level [120, 121, 122]) == neg1
      return (c1 && c2 && c3 && c4 && c5 && c6 && e1 && e2 && p1 && p2 && p3 && p4 && p5 && p6))

def check_cli_classify_token : Bool :=
  Id.run
    (do
      let c0 : Bool := (cli_classify_token []) == 0
      let c1 : Bool := (cli_classify_token [45]) == 0
      let c2 : Bool := (cli_classify_token [102, 111, 111]) == 0
      let c3 : Bool := (cli_classify_token [45, 118]) == 1
      let c4 : Bool := (cli_classify_token [45, 97, 98, 99]) == 1
      let c5 : Bool := (cli_classify_token [45, 45]) == 3
      let c6 : Bool := (cli_classify_token [45, 45, 118, 101, 114, 98, 111, 115, 101]) == 2
      return (c0 && c1 && c2 && c3 && c4 && c5 && c6))

theorem lemma_path_splitext_idx : (check_path_splitext_idx) = true := by native_decide

theorem lemma_log_should_emit : (check_log_should_emit) = true := by native_decide

theorem lemma_cli_classify_token : (check_cli_classify_token) = true := by native_decide

set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def Depth :=
  { d : Nat // 0 ≤ d ∧ d ≤ 512 }

def is_json_ws (b : Int64) : Bool :=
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
            if h4 : b == 13 then
              return true
            else
              return false)

def is_ascii_digit (b : Int64) : Bool :=
  (b ≥ 48 && b ≤ 57)

def is_hex_digit (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : (b ≥ 48 && b ≤ 57) then
        return true
      if h2 : (b ≥ 65 && b ≤ 70) then
        return true
      if h3 : (b ≥ 97 && b ≤ 102) then
        return true
      return false)

def hex_digit_val (b : Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      if h1 : (b ≥ 48 && b ≤ 57) then
        return (b - 48)
      if h2 : (b ≥ 65 && b ≤ 70) then
        return (b - 55)
      if h3 : (b ≥ 97 && b ≤ 102) then
        return (b - 87)
      return err)

def to_hex_byte (n : Int64) : Int64 :=
  Id.run
    (do
      let mut v : Int64 := (n % 16)
      if h1 : v < 0 then
        v := (v + 16)
      if h2 : v < 10 then
        return (48 + v)
      return (87 + v))

def skip_ws (data : List Int64) (pos : Nat) : Nat :=
  Id.run
    (do
      let n : Nat := (data).length
      let mut i : Nat := pos
      while (i < n && (is_json_ws data[i]!)) do
        i := (i + 1)
      return i)

def _utf8_bytes (cp : Int64) : List Int64 :=
  Id.run
    (do
      let mut u : List Int64 := []
      if h1 : cp < 128 then
        u := u ++ [cp]
      else
        if h2 : cp < 2048 then
          u := u ++ [(192 + (cp / 64))]
          u := u ++ [(128 + (cp % 64))]
        else
          if h3 : cp < 65536 then
            u := u ++ [(224 + (cp / 4096))]
            u := u ++ [(128 + ((cp / 64) % 64))]
            u := u ++ [(128 + (cp % 64))]
          else
            u := u ++ [(240 + (cp / 262144))]
            u := u ++ [(128 + ((cp / 4096) % 64))]
            u := u ++ [(128 + ((cp / 64) % 64))]
            u := u ++ [(128 + (cp % 64))]
      return u)

def escape_json_bytes (data : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let n : Nat := (data).length
      let mut i : Nat := 0
      while i < n do
        let b : Int64 := data[i]!
        let esc_ch : Int64 :=
          (if b == 34 then 34
          else
            (if b == 92 then 92
            else
              (if b == 8 then 98
              else
                (if b == 12 then 102
                else (if b == 10 then 110 else (if b == 13 then 114 else (if b == 9 then 116 else 0)))))))
        if h1 : esc_ch != 0 then
          out := out ++ [92]
          out := out ++ [esc_ch]
        else
          if h2 : (b ≥ 0 && b < 32) then
            out := out ++ [92]
            out := out ++ [117]
            out := out ++ [48]
            out := out ++ [48]
            out := out ++ [(to_hex_byte (b / 16))]
            out := out ++ [(to_hex_byte (b % 16))]
          else
            out := out ++ [b]
        i := (i + 1)
      return out)

def _parse_hex4 (data : List Int64) (pos : Nat) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      if h1 : (pos + 4) > (data).length then
        return err
      let d0 : Int64 := (hex_digit_val data[pos]!)
      let d1 : Int64 := (hex_digit_val data[(pos + 1)]!)
      let d2 : Int64 := (hex_digit_val data[(pos + 2)]!)
      let d3 : Int64 := (hex_digit_val data[(pos + 3)]!)
      if h2 : d0 < 0 then
        return err
      if h3 : d1 < 0 then
        return err
      if h4 : d2 < 0 then
        return err
      if h5 : d3 < 0 then
        return err
      return ((((d0 * 4096) + (d1 * 256)) + (d2 * 16)) + d3))

def _simple_escape_byte (nxt : Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      if h1 : nxt == 34 then
        return 34
      else
        if h2 : nxt == 92 then
          return 92
        else
          if h3 : nxt == 47 then
            return 47
          else
            if h4 : nxt == 98 then
              return 8
            else
              if h5 : nxt == 102 then
                return 12
              else
                if h6 : nxt == 110 then
                  return 10
                else
                  if h7 : nxt == 114 then
                    return 13
                  else
                    if h8 : nxt == 116 then
                      return 9
                    else
                      return err)

def unescape_json_bytes (data : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let n : Nat := (data).length
      let mut i : Nat := 0
      while i < n do
        let b : Int64 := data[i]!
        if h1 : b != 92 then
          out := out ++ [b]
          i := (i + 1)
          continue
        if h2 : (i + 1) ≥ n then
          out := out ++ [b]
          i := (i + 1)
          continue
        let nxt : Int64 := data[(i + 1)]!
        let simple : Int64 := (_simple_escape_byte nxt)
        if h3 : simple ≥ 0 then
          out := out ++ [simple]
          i := (i + 2)
          continue
        let is_u : Bool := (if nxt == 117 then true else false)
        if h4 : !(is_u) then
          out := out ++ [b]
          i := (i + 1)
          continue
        let cp : Int64 := (_parse_hex4 data (i + 2))
        if h5 : cp < 0 then
          out := out ++ [b]
          i := (i + 1)
          continue
        let mut step : Nat := 6
        let mut full_cp : Int64 := cp
        if h6 : (cp ≥ 55296 && cp ≤ 56319) then
          if h7 : (i + 12) ≤ n then
            if h8 : (data[(i + 6)]! == 92 && data[(i + 7)]! == 117) then
              let low : Int64 := (_parse_hex4 data (i + 8))
              if h9 : (low ≥ 56320 && low ≤ 57343) then
                full_cp := ((65536 + ((cp - 55296) * 1024)) + (low - 56320))
                step := 12
        let u : List Int64 := (_utf8_bytes full_cp)
        let mut j : Nat := 0
        let ulen : Nat := (u).length
        while j < ulen do
          out := out ++ [u[j]!]
          j := (j + 1)
        i := (i + step)
      return out)

def validate_json_number (data : List Int64) (start : Nat) : Nat :=
  Id.run
    (do
      let err : Nat := 0
      let n : Nat := (data).length
      let mut i : Nat := start
      if h1 : i ≥ n then
        return err
      let d_lead : Int64 := data[i]!
      let lead_sign : Bool := (if d_lead == 45 then true else false)
      if h2 : lead_sign then
        i := (i + 1)
        if h3 : i ≥ n then
          return err
      let d_int : Int64 := data[i]!
      let lead_zero : Bool := (if d_int == 48 then true else false)
      if h4 : lead_zero then
        i := (i + 1)
        if h5 : (i < n && (is_ascii_digit data[i]!)) then
          return err
      else
        if h6 : (d_int ≥ 49 && d_int ≤ 57) then
          i := (i + 1)
          while (i < n && (is_ascii_digit data[i]!)) do
            i := (i + 1)
        else
          return err
      if h7 : i < n then
        let d_dot : Int64 := data[i]!
        let has_dot : Bool := (if d_dot == 46 then true else false)
        if h8 : has_dot then
          i := (i + 1)
          if h9 : i ≥ n then
            return err
          if h10 : !((is_ascii_digit data[i]!)) then
            return err
          while (i < n && (is_ascii_digit data[i]!)) do
            i := (i + 1)
      if h11 : i < n then
        let ch : Int64 := data[i]!
        let is_exp : Bool := (if ch == 101 then true else (if ch == 69 then true else false))
        if h12 : is_exp then
          i := (i + 1)
          if h13 : i ≥ n then
            return err
          let sgn : Int64 := data[i]!
          let is_sgn : Bool := (if sgn == 43 then true else (if sgn == 45 then true else false))
          if h14 : is_sgn then
            i := (i + 1)
            if h15 : i ≥ n then
              return err
          if h16 : !((is_ascii_digit data[i]!)) then
            return err
          while (i < n && (is_ascii_digit data[i]!)) do
            i := (i + 1)
      return i)

def _is_valid_escape (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 34 then
        return true
      else
        if h2 : b == 92 then
          return true
        else
          if h3 : b == 47 then
            return true
          else
            if h4 : b == 98 then
              return true
            else
              if h5 : b == 102 then
                return true
              else
                if h6 : b == 110 then
                  return true
                else
                  if h7 : b == 114 then
                    return true
                  else
                    if h8 : b == 116 then
                      return true
                    else
                      return false)

def validate_json_string (data : List Int64) (start : Nat) : Nat :=
  Id.run
    (do
      let err : Nat := 0
      let n : Nat := (data).length
      if h1 : start ≥ n then
        return err
      if h2 : data[start]! != 34 then
        return err
      let mut i : Nat := (start + 1)
      while i < n do
        let b : Int64 := data[i]!
        let b_kind : Nat := (if b == 34 then 1 else (if b == 92 then 2 else 0))
        if h3 : b_kind == 1 then
          return (i + 1)
        else
          if h4 : b_kind == 2 then
            if h5 : (i + 1) ≥ n then
              return err
            let nxt : Int64 := data[(i + 1)]!
            if h6 : (_is_valid_escape nxt) then
              i := i + 2
            else
              let is_u_esc : Bool := (if nxt == 117 then true else false)
              if h7 : !(is_u_esc) then
                return err
              let cp : Int64 := (_parse_hex4 data (i + 2))
              if h8 : cp < 0 then
                return err
              i := i + 6
          else
            if h9 : (b ≥ 0 && b < 32) then
              return err
            i := (i + 1)
      return err)

def _match_literal4 (data : List Int64) (pos : Nat) (c0 : Int64) (c1 : Int64) (c2 : Int64) (c3 : Int64) : Bool :=
  Id.run
    (do
      if h1 : (pos + 4) > (data).length then
        return false
      if h2 : data[pos]! != c0 then
        return false
      if h3 : data[(pos + 1)]! != c1 then
        return false
      if h4 : data[(pos + 2)]! != c2 then
        return false
      if h5 : data[(pos + 3)]! != c3 then
        return false
      return true)

def _match_false (data : List Int64) (pos : Nat) : Bool :=
  Id.run
    (do
      if h1 : (pos + 5) > (data).length then
        return false
      if h2 : data[pos]! != 102 then
        return false
      if h3 : data[(pos + 1)]! != 97 then
        return false
      if h4 : data[(pos + 2)]! != 108 then
        return false
      if h5 : data[(pos + 3)]! != 115 then
        return false
      if h6 : data[(pos + 4)]! != 101 then
        return false
      return true)

def _stack_push (xs : List Int64) (val : Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let n : Nat := (xs).length
      let mut i : Nat := 0
      while i < n do
        out := out ++ [xs[i]!]
        i := (i + 1)
      out := out ++ [val]
      return out)

def _stack_drop_last (xs : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let n : Nat := (xs).length
      let mut i : Nat := 0
      while (i + 1) < n do
        out := out ++ [xs[i]!]
        i := (i + 1)
      return out)

def json_validate (data : List Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (data).length
      let mut pos : Nat := (skip_ws data 0)
      if h1 : pos ≥ n then
        return false
      let mut stack : List Int64 := []
      let mut state : Nat := 0
      while pos < n do
        pos := (skip_ws data pos)
        if h2 : pos ≥ n then
          return state == 8
        let b : Int64 := data[pos]!
        let mut do_pop : Bool := false
        let mut push_val : Int64 := 0
        if h3 : state == 8 then
          return false
        else
          if h4 : state == 1 then
            if h5 : b == 125 then
              do_pop := true
              pos := (pos + 1)
            else
              if h6 : b == 34 then
                let end_s : Nat := (validate_json_string data pos)
                if h7 : end_s == 0 then
                  return false
                pos := end_s
                state := 3
              else
                return false
          else
            if h8 : state == 2 then
              if h9 : b == 34 then
                let end_k : Nat := (validate_json_string data pos)
                if h10 : end_k == 0 then
                  return false
                pos := end_k
                state := 3
              else
                return false
            else
              if h11 : state == 3 then
                if h12 : b == 58 then
                  pos := (pos + 1)
                  state := 4
                else
                  return false
              else
                if h13 : state == 5 then
                  if h14 : b == 44 then
                    pos := (pos + 1)
                    state := 2
                  else
                    if h15 : b == 125 then
                      do_pop := true
                      pos := (pos + 1)
                    else
                      return false
                else
                  if h16 : state == 7 then
                    if h17 : b == 44 then
                      pos := (pos + 1)
                      state := 0
                    else
                      if h18 : b == 93 then
                        do_pop := true
                        pos := (pos + 1)
                      else
                        return false
                  else
                    if h19 : (state == 6 && b == 93) then
                      do_pop := true
                      pos := (pos + 1)
                    else
                      let vkind : Nat :=
                        (if b == 123 then 1
                        else
                          (if b == 91 then 2
                          else
                            (if b == 34 then 3
                            else
                              (if b == 116 then 4
                              else (if b == 102 then 5 else (if b == 110 then 6 else (if b == 45 then 7 else 0)))))))
                      if h20 : vkind == 1 then
                        if h21 : (stack).length ≥ 512 then
                          return false
                        push_val := 1
                        pos := (pos + 1)
                        state := 1
                      else
                        if h22 : vkind == 2 then
                          if h23 : (stack).length ≥ 512 then
                            return false
                          push_val := 2
                          pos := (pos + 1)
                          state := 6
                        else
                          let mut end_v : Nat := 0
                          if h24 : vkind == 3 then
                            end_v := (validate_json_string data pos)
                          else
                            if h25 : vkind == 4 then
                              if h26 : (_match_literal4 data pos 116 114 117 101) then
                                end_v := (pos + 4)
                            else
                              if h27 : vkind == 5 then
                                if h28 : (_match_false data pos) then
                                  end_v := (pos + 5)
                              else
                                if h29 : vkind == 6 then
                                  if h30 : (_match_literal4 data pos 110 117 108 108) then
                                    end_v := (pos + 4)
                                else
                                  if h31 : vkind == 7 then
                                    end_v := (validate_json_number data pos)
                                  else
                                    if h32 : (is_ascii_digit b) then
                                      end_v := (validate_json_number data pos)
                          if h33 : end_v == 0 then
                            return false
                          pos := end_v
                          if h34 : (stack).length == 0 then
                            state := 8
                          else
                            let top_k : Int64 := stack[((stack).length - 1)]!
                            if h35 : top_k == 1 then
                              state := 5
                            else
                              state := 7
        if h36 : do_pop then
          let mut next_stack : List Int64 := []
          let slen : Nat := (stack).length
          let mut si : Nat := 0
          while (si + 1) < slen do
            next_stack := next_stack ++ [stack[si]!]
            si := (si + 1)
          stack := next_stack
          if h37 : (stack).length == 0 then
            state := 8
          else
            let pop_top : Int64 := stack[((stack).length - 1)]!
            if h38 : pop_top == 1 then
              state := 5
            else
              state := 7
        if h39 : push_val != 0 then
          stack := stack ++ [push_val]
      return state == 8)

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

def check_escape_unescape_roundtrip : Bool :=
  Id.run
    (do
      let raw : List Int64 := [97, 34, 98, 92, 99, 10, 9, 13, 8, 12, 1]
      let esc : List Int64 := (escape_json_bytes raw)
      let rt : List Int64 := (unescape_json_bytes esc)
      return (_list_eq raw rt))

def check_valid_json_docs : Bool :=
  Id.run
    (do
      if h1 : !((json_validate [123, 125])) then
        return false
      if h2 : !((json_validate [91, 93])) then
        return false
      let doc : List Int64 :=
        [123, 34, 97, 34, 58, 32, 91, 49, 44, 32, 116, 114, 117, 101, 44, 32, 110, 117, 108, 108, 44, 32, 34, 104, 105,
          92, 110, 34, 93, 125]
      return (json_validate doc))

def check_invalid_json_docs : Bool :=
  Id.run
    (do
      if h1 : (json_validate [91, 49, 44, 93]) then
        return false
      if h2 : (json_validate [123, 97, 58, 49, 125]) then
        return false
      if h3 : (json_validate [48, 49]) then
        return false
      if h4 : (json_validate [49, 46]) then
        return false
      if h5 : (json_validate [123, 34, 97, 34, 58, 49, 44, 125]) then
        return false
      if h6 : (json_validate []) then
        return false
      return true)

theorem lemma_skip_ws : ((skip_ws [32, 9, 13, 10, 52, 50] 0) == 4) = true := by native_decide

theorem lemma_escape_unescape_roundtrip : (check_escape_unescape_roundtrip) = true := by native_decide

theorem lemma_valid_json_docs : (check_valid_json_docs) = true := by native_decide

theorem lemma_invalid_json_docs : (check_invalid_json_docs) = true := by native_decide

theorem lemma_validate_number :
    (((validate_json_number [45, 49, 50, 46, 51, 52, 101, 43, 53] 0) == 9 && (validate_json_number [48, 49] 0) == 0)) =
      true :=
  by native_decide

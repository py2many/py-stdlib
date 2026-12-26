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
      if h1 : cp < 128 then
        return [cp]
      if h2 : cp < 2048 then
        return [(192 + (cp / 64)), (128 + (cp % 64))]
      if h3 : cp < 65536 then
        return [(224 + (cp / 4096)), (128 + ((cp / 64) % 64)), (128 + (cp % 64))]
      return [(240 + (cp / 262144)), (128 + ((cp / 4096) % 64)), (128 + ((cp / 64) % 64)), (128 + (cp % 64))])

def _escape_control_byte (b : Int64) : List Int64 :=
  Id.run
    (do
      if h1 : (b ≥ 0 && b < 32) then
        return [92, 117, 48, 48, (to_hex_byte (b / 16)), (to_hex_byte (b % 16))]
      return [b])

def escape_json_byte (b : Int64) : List Int64 :=
  Id.run
    (do
      if h1 : b == 34 then
        return [92, 34]
      else
        if h2 : b == 92 then
          return [92, 92]
        else
          if h3 : b == 8 then
            return [92, 98]
          else
            if h4 : b == 12 then
              return [92, 102]
            else
              if h5 : b == 10 then
                return [92, 110]
              else
                if h6 : b == 13 then
                  return [92, 114]
                else
                  if h7 : b == 9 then
                    return [92, 116]
                  else
                    return (_escape_control_byte b))

def escape_json_bytes (data : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      for b in data do
        for e in (escape_json_byte b) do
          out := out ++ [e]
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
      if h2 : (d0 < 0 || d1 < 0 || d2 < 0 || d3 < 0) then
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

def _is_u_byte (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 117 then
        return true
      else
        return false)

def _surrogate_codepoint (data : List Int64) (pos : Nat) (high : Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      if h1 : (high < 55296 || high > 56319) then
        return err
      if h2 : (pos + 12) > (data).length then
        return err
      if h3 : (data[(pos + 6)]! != 92 || data[(pos + 7)]! != 117) then
        return err
      let low : Int64 := (_parse_hex4 data (pos + 8))
      if h4 : (low < 56320 || low > 57343) then
        return err
      return ((65536 + ((high - 55296) * 1024)) + (low - 56320)))

def unescape_json_bytes (data : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let n : Nat := (data).length
      let mut i : Nat := 0
      while i < n do
        let b : Int64 := data[i]!
        if h1 : (b != 92 || (i + 1) ≥ n) then
          out := out ++ [b]
          i := (i + 1)
          continue
        let nxt : Int64 := data[(i + 1)]!
        let simple : Int64 := (_simple_escape_byte nxt)
        if h2 : simple ≥ 0 then
          out := out ++ [simple]
          i := (i + 2)
          continue
        if h3 : !((_is_u_byte nxt)) then
          out := out ++ [b]
          i := (i + 1)
          continue
        let cp : Int64 := (_parse_hex4 data (i + 2))
        if h4 : cp < 0 then
          out := out ++ [b]
          i := (i + 1)
          continue
        let pair_cp : Int64 := (_surrogate_codepoint data i cp)
        let mut step : Nat := 6
        let mut full_cp : Int64 := cp
        if h5 : pair_cp ≥ 0 then
          full_cp := pair_cp
          step := 12
        for ub in (_utf8_bytes full_cp) do
          out := out ++ [ub]
        i := (i + step)
      return out)

def _scan_digits (data : List Int64) (start : Nat) : Nat :=
  Id.run
    (do
      let n : Nat := (data).length
      let mut i : Nat := start
      while (i < n && (is_ascii_digit data[i]!)) do
        i := (i + 1)
      return i)

def _is_minus (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 45 then
        return true
      else
        return false)

def _is_zero (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 48 then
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

def _is_exp (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 101 then
        return true
      else
        if h2 : b == 69 then
          return true
        else
          return false)

def _is_sign (b : Int64) : Bool :=
  Id.run
    (do
      if h1 : b == 43 then
        return true
      else
        if h2 : b == 45 then
          return true
        else
          return false)

def validate_json_number (data : List Int64) (start : Nat) : Nat :=
  Id.run
    (do
      let err : Nat := 0
      let n : Nat := (data).length
      let mut i : Nat := start
      if h1 : i ≥ n then
        return err
      if h2 : (_is_minus data[i]!) then
        i := (i + 1)
        if h3 : i ≥ n then
          return err
      let d_int : Int64 := data[i]!
      let lead_zero : Bool := (_is_zero d_int)
      if h4 : lead_zero then
        i := (i + 1)
        if h5 : (i < n && (is_ascii_digit data[i]!)) then
          return err
      if h6 : !(lead_zero) then
        if h7 : (d_int < 49 || d_int > 57) then
          return err
        i := (_scan_digits data (i + 1))
      if h8 : (i < n && (_is_dot data[i]!)) then
        i := (i + 1)
        if h9 : (i ≥ n || !((is_ascii_digit data[i]!))) then
          return err
        i := (_scan_digits data i)
      if h10 : (i < n && (_is_exp data[i]!)) then
        i := (i + 1)
        if h11 : i ≥ n then
          return err
        if h12 : (_is_sign data[i]!) then
          i := (i + 1)
          if h13 : i ≥ n then
            return err
        if h14 : !((is_ascii_digit data[i]!)) then
          return err
        i := (_scan_digits data i)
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

def _validate_escape_len (data : List Int64) (pos : Nat) : Nat :=
  Id.run
    (do
      if h1 : (pos + 1) ≥ (data).length then
        return 0
      let nxt : Int64 := data[(pos + 1)]!
      if h2 : (_is_valid_escape nxt) then
        return 2
      if h3 : !((_is_u_byte nxt)) then
        return 0
      if h4 : (_parse_hex4 data (pos + 2)) < 0 then
        return 0
      return 6)

def validate_json_string (data : List Int64) (start : Nat) : Nat :=
  Id.run
    (do
      let err : Nat := 0
      let n : Nat := (data).length
      if h1 : (start ≥ n || data[start]! != 34) then
        return err
      let mut i : Nat := (start + 1)
      while i < n do
        let b : Int64 := data[i]!
        if h2 : b == 34 then
          return (i + 1)
        if h3 : b == 92 then
          let esc_len : Nat := (_validate_escape_len data i)
          if h4 : esc_len == 0 then
            return err
          i := (i + esc_len)
          continue
        if h5 : (b ≥ 0 && b < 32) then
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
      for x in xs do
        out := out ++ [x]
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

def _json_value_kind (b : Int64) : Nat :=
  Id.run
    (do
      if h1 : b == 123 then
        return 1
      else
        if h2 : b == 91 then
          return 2
        else
          if h3 : b == 34 then
            return 3
          else
            if h4 : b == 116 then
              return 4
            else
              if h5 : b == 102 then
                return 5
              else
                if h6 : b == 110 then
                  return 6
                else
                  if h7 : b == 45 then
                    return 7
                  else
                    return 0)

def _after_value_state (stack : List Int64) : Nat :=
  Id.run
    (do
      if h1 : (stack).length == 0 then
        return 8
      let top_k : Int64 := stack[((stack).length - 1)]!
      if h2 : top_k == 1 then
        return 5
      else
        return 7)

def _scalar_value_end (data : List Int64) (pos : Nat) (b : Int64) (vkind : Nat) : Nat :=
  Id.run
    (do
      if h1 : vkind == 3 then
        return (validate_json_string data pos)
      if h2 : vkind == 4 then
        if h3 : (_match_literal4 data pos 116 114 117 101) then
          return (pos + 4)
        return 0
      if h4 : vkind == 5 then
        if h5 : (_match_false data pos) then
          return (pos + 5)
        return 0
      if h6 : vkind == 6 then
        if h7 : (_match_literal4 data pos 110 117 108 108) then
          return (pos + 4)
        return 0
      if h8 : (vkind == 7 || (is_ascii_digit b)) then
        return (validate_json_number data pos)
      return 0)

def _container_open_state (vkind : Nat) : Nat :=
  Id.run
    (do
      if h1 : vkind == 1 then
        return 1
      else
        return 6)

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
        if h3 : state == 8 then
          return false
        let mut do_pop : Bool := false
        if h4 : state == 1 then
          if h5 : b == 125 then
            do_pop := true
          if h6 : b != 125 then
            if h7 : b != 34 then
              return false
            let end_s : Nat := (validate_json_string data pos)
            if h8 : end_s == 0 then
              return false
            pos := end_s
            state := 3
            continue
        if h9 : state == 2 then
          if h10 : b != 34 then
            return false
          let end_k : Nat := (validate_json_string data pos)
          if h11 : end_k == 0 then
            return false
          pos := end_k
          state := 3
          continue
        if h12 : state == 3 then
          if h13 : b != 58 then
            return false
          pos := (pos + 1)
          state := 4
          continue
        if h14 : state == 5 then
          if h15 : b == 44 then
            pos := (pos + 1)
            state := 2
            continue
          if h16 : b != 125 then
            return false
          do_pop := true
        if h17 : state == 7 then
          if h18 : b == 44 then
            pos := (pos + 1)
            state := 0
            continue
          if h19 : b != 93 then
            return false
          do_pop := true
        if h20 : (state == 6 && b == 93) then
          do_pop := true
        if h21 : do_pop then
          let mut next_stack : List Int64 := []
          let slen : Nat := (stack).length
          let mut si : Nat := 0
          while (si + 1) < slen do
            next_stack := next_stack ++ [stack[si]!]
            si := (si + 1)
          stack := next_stack
          if h22 : (stack).length == 0 then
            state := 8
          if h23 : (stack).length > 0 then
            let pop_top : Int64 := stack[((stack).length - 1)]!
            if h24 : pop_top == 1 then
              state := 5
            else
              state := 7
          pos := (pos + 1)
          continue
        let vkind : Nat := (_json_value_kind b)
        if h25 : (vkind == 1 || vkind == 2) then
          if h26 : (stack).length ≥ 512 then
            return false
          let push_k : Int64 := (if vkind == 1 then 1 else 2)
          stack := stack ++ [push_k]
          pos := (pos + 1)
          state := (_container_open_state vkind)
          continue
        let end_v : Nat := (_scalar_value_end data pos b vkind)
        if h27 : end_v == 0 then
          return false
        pos := end_v
        state := (_after_value_state stack)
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

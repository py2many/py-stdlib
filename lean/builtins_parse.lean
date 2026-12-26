set_option linter.unusedVariables false

def Radix :=
  { r : Nat // 2 ≤ r ∧ r ≤ 36 }

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def is_ascii_ws (code : Int64) : Bool :=
  Id.run
    (do
      if h1 : code == 32 then
        return true
      else
        if h2 : code == 9 then
          return true
        else
          if h3 : code == 10 then
            return true
          else
            if h4 : code == 11 then
              return true
            else
              if h5 : code == 12 then
                return true
              else
                if h6 : code == 13 then
                  return true
                else
                  return false)

def char_to_digit (code : Int64) (radix : Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      let mut d : Int64 := err
      if h1 : (code ≥ 48 && code ≤ 57) then
        d := (code - 48)
      else
        if h2 : (code ≥ 65 && code ≤ 90) then
          d := (code - 55)
        else
          if h3 : (code ≥ 97 && code ≤ 122) then
            d := (code - 87)
          else
            return err
      if h4 : d < radix then
        return d
      else
        return err)

def _is_prefix_pair (b0 : Int64) (b1 : Int64) (radix : Int64) : Bool :=
  Id.run
    (do
      if h1 : b0 == 48 then
        if h2 : radix == 16 then
          if h3 : b1 == 120 then
            return true
          else
            if h4 : b1 == 88 then
              return true
            else
              return false
        else
          if h5 : radix == 2 then
            if h6 : b1 == 98 then
              return true
            else
              if h7 : b1 == 66 then
                return true
              else
                return false
          else
            if h8 : radix == 8 then
              if h9 : b1 == 111 then
                return true
              else
                if h10 : b1 == 79 then
                  return true
                else
                  return false
            else
              return false
      else
        return false)

def _is_prefix_char (ch : Int64) : Bool :=
  Id.run
    (do
      if h1 : ch == 120 then
        return true
      else
        if h2 : ch == 88 then
          return true
        else
          if h3 : ch == 98 then
            return true
          else
            if h4 : ch == 66 then
              return true
            else
              if h5 : ch == 111 then
                return true
              else
                if h6 : ch == 79 then
                  return true
                else
                  return false)

def parse_int_valid (codes : List Int64) (radix : Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (codes).length
      let mut i : Nat := 0
      while (i < n && (is_ascii_ws codes[i]!)) do
        i := (i + 1)
      let mut end_ : Nat := n
      while (end_ > i && (is_ascii_ws codes[(end_ - 1)]!)) do
        end_ := (end_ - 1)
      if h1 : i ≥ end_ then
        return false
      let ch_s : Int64 := codes[i]!
      let is_sign : Nat := (if ch_s == 43 then 1 else (if ch_s == 45 then 1 else 0))
      if h2 : is_sign == 1 then
        i := (i + 1)
        if h3 : i ≥ end_ then
          return false
      if h4 : (i + 1) < end_ then
        if h5 : (_is_prefix_pair codes[i]! codes[(i + 1)]! radix) then
          i := (i + 2)
          if h6 : i ≥ end_ then
            return false
      if h7 : codes[i]! == 95 then
        if h8 : i ≥ 2 then
          if h9 : (codes[(i - 2)]! == 48 && (_is_prefix_char codes[(i - 1)]!)) then
            i := (i + 1)
            if h10 : i ≥ end_ then
              return false
          else
            return false
        else
          return false
      let mut saw_digit : Bool := false
      let mut prev_us : Bool := false
      while i < end_ do
        let c : Int64 := codes[i]!
        if h11 : c == 95 then
          if h12 : prev_us then
            return false
          prev_us := true
        else
          let d : Int64 := (char_to_digit c radix)
          if h13 : d < 0 then
            return false
          saw_digit := true
          prev_us := false
        i := (i + 1)
      return (saw_digit && !(prev_us)))

def parse_int_radix (codes : List Int64) (radix : Int64) : Int64 :=
  Id.run
    (do
      let n : Nat := (codes).length
      let mut i : Nat := 0
      while (i < n && (is_ascii_ws codes[i]!)) do
        i := (i + 1)
      let mut end_ : Nat := n
      while (end_ > i && (is_ascii_ws codes[(end_ - 1)]!)) do
        end_ := (end_ - 1)
      let mut neg : Bool := false
      if h1 : i < end_ then
        let ch0 : Int64 := codes[i]!
        let sign_step : Nat := (if ch0 == 45 then 1 else (if ch0 == 43 then 1 else 0))
        if h2 : ch0 == 45 then
          neg := true
        else
          neg := false
        i := (i + sign_step)
      if h3 : (i + 1) < end_ then
        if h4 : (_is_prefix_pair codes[i]! codes[(i + 1)]! radix) then
          i := (i + 2)
      let mut acc : Int64 := 0
      while i < end_ do
        let c : Int64 := codes[i]!
        if h5 : c != 95 then
          let d : Int64 := (char_to_digit c radix)
          if h6 : d ≥ 0 then
            acc := ((acc * radix) + d)
        i := (i + 1)
      if h7 : neg then
        return (-(acc))
      else
        return acc)

def _is_cont (b : Int64) : Bool :=
  (b ≥ 128 && b ≤ 191)

def _utf8_seq_len (b0 : Int64) : Nat :=
  Id.run
    (do
      if h1 : (b0 ≥ 0 && b0 ≤ 127) then
        return 1
      if h2 : (b0 ≥ 194 && b0 ≤ 223) then
        return 2
      if h3 : (b0 ≥ 224 && b0 ≤ 239) then
        return 3
      if h4 : (b0 ≥ 240 && b0 ≤ 244) then
        return 4
      return 0)

def _utf8_c1_ok (b0 : Int64) (c1 : Int64) : Bool :=
  Id.run
    (do
      if h1 : !((_is_cont c1)) then
        return false
      if h2 : b0 == 224 then
        return c1 ≥ 160
      else
        if h3 : b0 == 237 then
          return c1 < 160
        else
          return true)

def _utf8_d1_ok (b0 : Int64) (d1 : Int64) : Bool :=
  Id.run
    (do
      if h1 : !((_is_cont d1)) then
        return false
      if h2 : b0 == 240 then
        return d1 ≥ 144
      else
        if h3 : b0 == 244 then
          return d1 < 144
        else
          return true)

def validate_utf8 (bs : List Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (bs).length
      let mut i : Nat := 0
      while i < n do
        let b0 : Int64 := bs[i]!
        let seq_len : Nat := (_utf8_seq_len b0)
        if h1 : seq_len == 1 then
          i := (i + 1)
        else
          if h2 : seq_len == 2 then
            if h3 : ((i + 1) ≥ n || !((_is_cont bs[(i + 1)]!))) then
              return false
            i := (i + 2)
          else
            if h4 : seq_len == 3 then
              if h5 : (i + 2) ≥ n then
                return false
              if h6 : (!((_utf8_c1_ok b0 bs[(i + 1)]!)) || !((_is_cont bs[(i + 2)]!))) then
                return false
              i := (i + 3)
            else
              if h7 : seq_len == 4 then
                if h8 : (i + 3) ≥ n then
                  return false
                if h9 :
                    (!((_utf8_d1_ok b0 bs[(i + 1)]!)) || !((_is_cont bs[(i + 2)]!)) || !((_is_cont bs[(i + 3)]!))) then
                  return false
                i := (i + 4)
              else
                return false
      return true)

def complex_add_re (ar : Int64) (ai : Int64) (br : Int64) (bi : Int64) : Int64 :=
  (ar + br)

def complex_add_im (ar : Int64) (ai : Int64) (br : Int64) (bi : Int64) : Int64 :=
  (ai + bi)

def complex_mul_re (ar : Int64) (ai : Int64) (br : Int64) (bi : Int64) : Int64 :=
  ((ar * br) - (ai * bi))

def complex_mul_im (ar : Int64) (ai : Int64) (br : Int64) (bi : Int64) : Int64 :=
  ((ar * bi) + (ai * br))

theorem digit_parsing_cases :
    (((char_to_digit 48 10) == 0 && (char_to_digit 57 10) == 9 && (char_to_digit 65 16) == 10 &&
            (char_to_digit 102 16) == 15 &&
          (char_to_digit 103 16) == (0 - 1) &&
        (char_to_digit 50 2) == (0 - 1))) =
      true :=
  by native_decide

theorem parse_int_examples :
    (((parse_int_valid [32, 45, 52, 50, 32] 10) && (parse_int_radix [32, 45, 52, 50, 32] 10) == (0 - 42) &&
                  (parse_int_radix [48, 120, 102, 102] 16) == 255 &&
                (parse_int_radix [49, 95, 48, 48, 48] 10) == 1000 &&
              (parse_int_radix [48, 98, 49, 48, 49, 48] 2) == 10 &&
            !((parse_int_valid [49, 95] 10)) &&
          !((parse_int_valid [95, 49] 10)) &&
        !((parse_int_valid [49, 95, 95, 48] 10)))) =
      true :=
  by native_decide

theorem validate_utf8_cases :
    (((validate_utf8 [65, 66, 67]) && (validate_utf8 [195, 169]) && (validate_utf8 [226, 130, 172]) &&
                (validate_utf8 [240, 159, 152, 128]) &&
              !((validate_utf8 [192, 175])) &&
            !((validate_utf8 [237, 160, 128])) &&
          !((validate_utf8 [244, 144, 128, 128])) &&
        !((validate_utf8 [195])))) =
      true :=
  by native_decide

theorem complex_mul_i_squared :
    (((complex_mul_re 0 1 0 1) == (0 - 1) && (complex_mul_im 0 1 0 1) == 0 && (complex_add_re 2 3 4 (0 - 1)) == 6 &&
        (complex_add_im 2 3 4 (0 - 1)) == 2)) =
      true :=
  by native_decide

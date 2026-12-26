set_option linter.unusedVariables false

def Radix :=
  { r : Nat // 2 ≤ r ∧ r ≤ 36 }

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def is_ascii_ws (code : Int64) : Bool :=
  (code == 32 || code == 9 || code == 10 || code == 13 || code == 11 || code == 12)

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
      if h1 : b0 != 48 then
        return false
      if h2 : radix == 16 then
        if h3 : b1 == 120 then
          return true
        if h4 : b1 == 88 then
          return true
        return false
      if h5 : radix == 2 then
        if h6 : b1 == 98 then
          return true
        if h7 : b1 == 66 then
          return true
        return false
      if h8 : radix == 8 then
        if h9 : b1 == 111 then
          return true
        if h10 : b1 == 79 then
          return true
        return false
      return false)

def _is_prefix_char (ch : Int64) : Bool :=
  Id.run
    (do
      if h1 : ch == 120 then
        return true
      if h2 : ch == 88 then
        return true
      if h3 : ch == 98 then
        return true
      if h4 : ch == 66 then
        return true
      if h5 : ch == 111 then
        return true
      if h6 : ch == 79 then
        return true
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
      if h2 : (codes[i]! == 43 || codes[i]! == 45) then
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
      if h1 : (i < end_ && codes[i]! == 45) then
        neg := true
        i := (i + 1)
      else
        if h2 : (i < end_ && codes[i]! == 43) then
          i := (i + 1)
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

def validate_utf8 (bs : List Int64) : Bool :=
  Id.run
    (do
      let n : Nat := (bs).length
      let mut i : Nat := 0
      while i < n do
        let b0 : Int64 := bs[i]!
        if h1 : (b0 < 0 || b0 > 255) then
          return false
        if h2 : b0 ≤ 127 then
          i := (i + 1)
        else
          if h3 : (b0 ≥ 194 && b0 ≤ 223) then
            if h4 : ((i + 1) ≥ n || !((_is_cont bs[(i + 1)]!))) then
              return false
            i := (i + 2)
          else
            if h5 : (b0 ≥ 224 && b0 ≤ 239) then
              if h6 : (i + 2) ≥ n then
                return false
              let c1 : Int64 := bs[(i + 1)]!
              let c2 : Int64 := bs[(i + 2)]!
              if h7 : (!((_is_cont c1)) || !((_is_cont c2))) then
                return false
              if h8 : (b0 == 224 && c1 < 160) then
                return false
              if h9 : (b0 == 237 && c1 ≥ 160) then
                return false
              i := (i + 3)
            else
              if h10 : (b0 ≥ 240 && b0 ≤ 244) then
                if h11 : (i + 3) ≥ n then
                  return false
                let d1 : Int64 := bs[(i + 1)]!
                let d2 : Int64 := bs[(i + 2)]!
                let d3 : Int64 := bs[(i + 3)]!
                if h12 : (!((_is_cont d1)) || !((_is_cont d2)) || !((_is_cont d3))) then
                  return false
                if h13 : (b0 == 240 && d1 < 144) then
                  return false
                if h14 : (b0 == 244 && d1 ≥ 144) then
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

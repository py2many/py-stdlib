set_option linter.unusedVariables false

def UnicodeScalar :=
  { c : Nat // 0 ≤ c ∧ c ≤ 1114111 }

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def BaseRadix :=
  { r : Nat // r = 2 ∨ r = 8 ∨ r = 16 }

def is_valid_unicode (c : Int64) : Bool :=
  (c ≥ 0 && c ≤ 1114111)

def is_surrogate (c : Int64) : Bool :=
  (c ≥ 55296 && c ≤ 57343)

def chr_utf8_len (c : UnicodeScalar) : Nat :=
  Id.run
    (do
      if h1 : c.val ≤ 127 then
        return 1
      else
        if h2 : c.val ≤ 2047 then
          return 2
        else
          if h3 : c.val ≤ 65535 then
            return 3
          else
            return 4)

def utf8_encode_scalar (c : Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      if h1 : c ≤ 127 then
        out := out ++ [c]
        return out
      else
        if h2 : c ≤ 2047 then
          out := out ++ [(192 + (c / 64))]
          out := out ++ [(128 + (c % 64))]
          return out
        else
          if h3 : c ≤ 65535 then
            out := out ++ [(224 + (c / 4096))]
            out := out ++ [(128 + ((c / 64) % 64))]
            out := out ++ [(128 + (c % 64))]
            return out
          else
            out := out ++ [(240 + (c / 262144))]
            out := out ++ [(128 + ((c / 4096) % 64))]
            out := out ++ [(128 + ((c / 64) % 64))]
            out := out ++ [(128 + (c % 64))]
            return out)

def utf8_to_ord (bs : List Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      let n : Nat := (bs).length
      if h1 : n == 1 then
        let a0 : Int64 := bs[0]!
        if h2 : (a0 ≥ 0 && a0 ≤ 127) then
          return a0
        else
          return err
      else
        if h3 : n == 2 then
          let b0 : Int64 := bs[0]!
          let b1 : Int64 := bs[1]!
          if h4 : (b0 ≥ 194 && b0 ≤ 223 && b1 ≥ 128 && b1 ≤ 191) then
            let cp2 : Int64 := (((b0 - 192) * 64) + (b1 - 128))
            return cp2
          else
            return err
        else
          if h5 : n == 3 then
            let c0 : Int64 := bs[0]!
            let c1 : Int64 := bs[1]!
            let c2 : Int64 := bs[2]!
            if h6 : (c0 ≥ 224 && c0 ≤ 239 && c1 ≥ 128 && c1 ≤ 191 && c2 ≥ 128 && c2 ≤ 191) then
              let cp3 : Int64 := ((((c0 - 224) * 4096) + ((c1 - 128) * 64)) + (c2 - 128))
              if h7 : cp3 ≥ 2048 then
                if h8 : (cp3 < 55296 || cp3 > 57343) then
                  return cp3
                else
                  return err
              else
                return err
            else
              return err
          else
            if h9 : n == 4 then
              let d0 : Int64 := bs[0]!
              let d1 : Int64 := bs[1]!
              let d2 : Int64 := bs[2]!
              let d3 : Int64 := bs[3]!
              if h10 :
                  (d0 ≥ 240 && d0 ≤ 244 && d1 ≥ 128 && d1 ≤ 191 && d2 ≥ 128 && d2 ≤ 191 && d3 ≥ 128 && d3 ≤ 191) then
                let cp4 : Int64 := (((((d0 - 240) * 262144) + ((d1 - 128) * 4096)) + ((d2 - 128) * 64)) + (d3 - 128))
                if h11 : (cp4 ≥ 65536 && cp4 ≤ 1114111) then
                  return cp4
                else
                  return err
              else
                return err
            else
              return err)

def hex_digit_lower (d : Int64) : Int64 :=
  Id.run
    (do
      let ten : Int64 := 10
      let forty8 : Int64 := 48
      let eighty7 : Int64 := 87
      if h1 : d < ten then
        let r1 : Int64 := (forty8 + d)
        return r1
      else
        let r2 : Int64 := (eighty7 + d)
        return r2)

def int_to_base_bytes (n : Int64) (radix : Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut mag : Int64 := n
      if h1 : n < 0 then
        out := out ++ [45]
        mag := (-(n))
      out := out ++ [48]
      if h2 : radix == 2 then
        out := out ++ [98]
      else
        if h3 : radix == 8 then
          out := out ++ [111]
        else
          out := out ++ [120]
      if h4 : mag == 0 then
        out := out ++ [48]
        return out
      let mut digits : List Int64 := []
      while mag > 0 do
        let d : Int64 := (mag % radix)
        digits := digits ++ [(hex_digit_lower d)]
        mag := (mag / radix)
      let mut i : Nat := (digits).length
      while i > 0 do
        i := (i - 1)
        out := out ++ [digits[i]!]
      return out)

def hex_padded_digits (val : Int64) (width : Nat) : List Int64 :=
  Id.run
    (do
      let mut res : List Int64 := []
      let mut shift : Nat := width
      while shift > 0 do
        shift := (shift - 1)
        let mut div : Int64 := 1
        let mut k : Nat := 0
        while k < shift do
          div := (div * 16)
          k := (k + 1)
        let d : Int64 := ((val / div) % 16)
        res := res ++ [(hex_digit_lower d)]
      return res)

def ascii_escape_codepoints (cps : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut i : Nat := 0
      while i < (cps).length do
        let c : Int64 := cps[i]!
        if h1 : c == 92 then
          out := out ++ [92]
          out := out ++ [92]
        else
          if h2 : c == 9 then
            out := out ++ [92]
            out := out ++ [116]
          else
            if h3 : c == 10 then
              out := out ++ [92]
              out := out ++ [110]
            else
              if h4 : c == 13 then
                out := out ++ [92]
                out := out ++ [114]
              else
                if h5 : (c ≥ 32 && c ≤ 126) then
                  out := out ++ [c]
                else
                  if h6 : (c ≥ 0 && c ≤ 255) then
                    out := out ++ [92]
                    out := out ++ [120]
                    let hx2 : List Int64 := (hex_padded_digits c 2)
                    let mut j2 : Nat := 0
                    while j2 < (hx2).length do
                      out := out ++ [hx2[j2]!]
                      j2 := (j2 + 1)
                  else
                    if h7 : (c ≥ 256 && c ≤ 65535) then
                      out := out ++ [92]
                      out := out ++ [117]
                      let hx4 : List Int64 := (hex_padded_digits c 4)
                      let mut j4 : Nat := 0
                      while j4 < (hx4).length do
                        out := out ++ [hx4[j4]!]
                        j4 := (j4 + 1)
                    else
                      out := out ++ [92]
                      out := out ++ [85]
                      let hx8 : List Int64 := (hex_padded_digits c 8)
                      let mut j8 : Nat := 0
                      while j8 < (hx8).length do
                        out := out ++ [hx8[j8]!]
                        j8 := (j8 + 1)
        i := (i + 1)
      return out)

theorem unicode_bounds_check :
    (((is_valid_unicode 0) && (is_valid_unicode 65) && (is_valid_unicode 1114111) && !((is_valid_unicode (0 - 1))) &&
              !((is_valid_unicode 1114112)) &&
            (is_surrogate 55296) &&
          (is_surrogate 57343) &&
        !((is_surrogate 65)))) =
      true :=
  by native_decide

theorem utf8_len_tiers :
    (((chr_utf8_len ⟨65, by omega⟩) == 1 && (chr_utf8_len ⟨233, by omega⟩) == 2 &&
          (chr_utf8_len ⟨8364, by omega⟩) == 3 &&
        (chr_utf8_len ⟨128512, by omega⟩) == 4)) =
      true :=
  by native_decide

theorem utf8_roundtrip_all_tiers :
    (((utf8_to_ord (utf8_encode_scalar 65)) == 65 && (utf8_to_ord (utf8_encode_scalar 233)) == 233 &&
            (utf8_to_ord (utf8_encode_scalar 8364)) == 8364 &&
          (utf8_to_ord (utf8_encode_scalar 128512)) == 128512 &&
        (utf8_to_ord [237, 160, 128]) == (0 - 1))) =
      true :=
  by native_decide

theorem int_to_base_examples :
    (((int_to_base_bytes 0 2) == [48, 98, 48] && (int_to_base_bytes 42 8) == [48, 111, 53, 50] &&
        (int_to_base_bytes (0 - 255) 16) == [45, 48, 120, 102, 102])) =
      true :=
  by native_decide

theorem ascii_escape_examples :
    (((ascii_escape_codepoints [10]) == [92, 110] && (ascii_escape_codepoints [233]) == [92, 120, 101, 57] &&
        (ascii_escape_codepoints [65, 66]) == [65, 66])) =
      true :=
  by native_decide

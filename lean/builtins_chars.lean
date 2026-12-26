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
      if h2 : c.val ≤ 2047 then
        return 2
      if h3 : c.val ≤ 65535 then
        return 3
      return 4)

def _utf8_tier (c : Int64) : Nat :=
  Id.run
    (do
      if h1 : c ≤ 127 then
        return 1
      if h2 : c ≤ 2047 then
        return 2
      if h3 : c ≤ 65535 then
        return 3
      return 4)

def utf8_encode_scalar (c : Int64) : List Int64 :=
  Id.run
    (do
      let __match_subj_1 := (_utf8_tier c)
      if h1 : __match_subj_1 == 1 then
        return [c]
      else
        if h2 : __match_subj_1 == 2 then
          return [(192 + (c / 64)), (128 + (c % 64))]
        else
          if h3 : __match_subj_1 == 3 then
            return [(224 + (c / 4096)), (128 + ((c / 64) % 64)), (128 + (c % 64))]
          else
            return [(240 + (c / 262144)), (128 + ((c / 4096) % 64)), (128 + ((c / 64) % 64)), (128 + (c % 64))])

def _is_cont (b : Int64) : Bool :=
  (b ≥ 128 && b ≤ 191)

def _utf8_dec1 (a0 : Int64) : Int64 :=
  (if (a0 ≥ 0 && a0 ≤ 127) then a0 else (0 - 1))

def _utf8_dec2 (b0 : Int64) (b1 : Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      if h1 : (b0 ≥ 194 && b0 ≤ 223 && (_is_cont b1)) then
        let cp : Int64 := (((b0 - 192) * 64) + (b1 - 128))
        return cp
      return err)

def _utf8_dec3 (c0 : Int64) (c1 : Int64) (c2 : Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      if h1 : !((c0 ≥ 224 && c0 ≤ 239 && (_is_cont c1) && (_is_cont c2))) then
        return err
      let cp : Int64 := ((((c0 - 224) * 4096) + ((c1 - 128) * 64)) + (c2 - 128))
      if h2 : cp < 2048 then
        return err
      if h3 : (cp ≥ 55296 && cp ≤ 57343) then
        return err
      return cp)

def _utf8_dec4 (d0 : Int64) (d1 : Int64) (d2 : Int64) (d3 : Int64) : Int64 :=
  Id.run
    (do
      let err : Int64 := (0 - 1)
      if h1 : !((d0 ≥ 240 && d0 ≤ 244 && (_is_cont d1) && (_is_cont d2) && (_is_cont d3))) then
        return err
      let cp : Int64 := (((((d0 - 240) * 262144) + ((d1 - 128) * 4096)) + ((d2 - 128) * 64)) + (d3 - 128))
      if h2 : (cp ≥ 65536 && cp ≤ 1114111) then
        return cp
      return err)

def utf8_to_ord (bs : List Int64) : Int64 :=
  Id.run
    (do
      let __match_subj_2 := (bs).length
      if h1 : __match_subj_2 == 1 then
        return (_utf8_dec1 bs[0]!)
      else
        if h2 : __match_subj_2 == 2 then
          return (_utf8_dec2 bs[0]! bs[1]!)
        else
          if h3 : __match_subj_2 == 3 then
            return (_utf8_dec3 bs[0]! bs[1]! bs[2]!)
          else
            if h4 : __match_subj_2 == 4 then
              return (_utf8_dec4 bs[0]! bs[1]! bs[2]! bs[3]!)
            else
              return (0 - 1))

def hex_digit_lower (d : Int64) : Int64 :=
  (if d < 10 then (48 + d) else (87 + d))

def int_to_base_bytes (n : Int64) (radix : Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      let mut mag : Int64 := n
      if h1 : n < 0 then
        out := out ++ [45]
        mag := (-(n))
      out := out ++ [48]
      let base_ch : Int64 := (if radix == 2 then 98 else (if radix == 8 then 111 else 120))
      out := out ++ [base_ch]
      if h2 : mag == 0 then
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

def _hex_tier (c : Int64) : Nat :=
  Id.run
    (do
      if h1 : (c ≥ 0 && c ≤ 255) then
        return 1
      if h2 : (c ≥ 256 && c ≤ 65535) then
        return 2
      return 3)

def _hex_escape (c : Int64) : List Int64 :=
  Id.run
    (do
      let tier : Nat := (_hex_tier c)
      let esc_ch : Int64 := (if tier == 1 then 120 else (if tier == 2 then 117 else 85))
      let width : Nat := (if tier == 1 then 2 else (if tier == 2 then 4 else 8))
      let mut out : List Int64 := [92, esc_ch]
      for d in (hex_padded_digits c width) do
        out := out ++ [d]
      return out)

def ascii_escape_codepoint (c : Int64) : List Int64 :=
  Id.run
    (do
      if h1 : c == 92 then
        return [92, 92]
      else
        if h2 : c == 9 then
          return [92, 116]
        else
          if h3 : c == 10 then
            return [92, 110]
          else
            if h4 : c == 13 then
              return [92, 114]
            else
              return (if (c ≥ 32 && c ≤ 126) then [c] else (_hex_escape c)))

def ascii_escape_codepoints (cps : List Int64) : List Int64 :=
  Id.run
    (do
      let mut out : List Int64 := []
      for c in cps do
        for b in (ascii_escape_codepoint c) do
          out := out ++ [b]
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

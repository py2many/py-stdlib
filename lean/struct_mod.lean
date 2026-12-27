set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def AlignVal :=
  { a : Nat // a ≥ 1 }

def EndianMode :=
  { m : Nat // 0 ≤ m ∧ m ≤ 4 }

def is_struct_ws (ch : UInt64) : Bool :=
  Id.run
    (do
      if h1 : ch == 32 then
        return true
      else
        if h2 : ch == 9 then
          return true
        else
          if h3 : ch == 10 then
            return true
          else
            if h4 : ch == 11 then
              return true
            else
              if h5 : ch == 12 then
                return true
              else
                if h6 : ch == 13 then
                  return true
                else
                  return false)

def parse_endian_mode (ch : UInt64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let two : Int64 := 2
      let three : Int64 := 3
      let four : Int64 := 4
      let neg1 : Int64 := (zero - one)
      if h1 : ch == 64 then
        return zero
      else
        if h2 : ch == 61 then
          return one
        else
          if h3 : ch == 60 then
            return two
          else
            if h4 : ch == 62 then
              return three
            else
              if h5 : ch == 33 then
                return four
              else
                return neg1)

def field_size (ch : UInt64) (native_long : Int64) : Int64 :=
  Id.run
    (do
      let z : Int64 := 0
      let s1 : Int64 := 1
      let s2 : Int64 := 2
      let s4 : Int64 := 4
      let s8 : Int64 := 8
      if h1 : ch == 120 then
        return s1
      else
        if h2 : ch == 99 then
          return s1
        else
          if h3 : ch == 98 then
            return s1
          else
            if h4 : ch == 66 then
              return s1
            else
              if h5 : ch == 63 then
                return s1
              else
                if h6 : ch == 104 then
                  return s2
                else
                  if h7 : ch == 72 then
                    return s2
                  else
                    if h8 : ch == 105 then
                      return s4
                    else
                      if h9 : ch == 73 then
                        return s4
                      else
                        if h10 : ch == 108 then
                          return native_long
                        else
                          if h11 : ch == 76 then
                            return native_long
                          else
                            if h12 : ch == 113 then
                              return s8
                            else
                              if h13 : ch == 81 then
                                return s8
                              else
                                if h14 : ch == 102 then
                                  return s4
                                else
                                  if h15 : ch == 100 then
                                    return s8
                                  else
                                    if h16 : ch == 115 then
                                      return s1
                                    else
                                      if h17 : ch == 112 then
                                        return s1
                                      else
                                        return z)

def field_align (ch : UInt64) (native_mode : Bool) (native_long : Int64) : Int64 :=
  Id.run
    (do
      let z : Int64 := 0
      let s1 : Int64 := 1
      let s2 : Int64 := 2
      let s4 : Int64 := 4
      let s8 : Int64 := 8
      if h1 : !(native_mode) then
        return s1
      if h2 : ch == 120 then
        return s1
      else
        if h3 : ch == 99 then
          return s1
        else
          if h4 : ch == 98 then
            return s1
          else
            if h5 : ch == 66 then
              return s1
            else
              if h6 : ch == 63 then
                return s1
              else
                if h7 : ch == 115 then
                  return s1
                else
                  if h8 : ch == 112 then
                    return s1
                  else
                    if h9 : ch == 104 then
                      return s2
                    else
                      if h10 : ch == 72 then
                        return s2
                      else
                        if h11 : ch == 105 then
                          return s4
                        else
                          if h12 : ch == 73 then
                            return s4
                          else
                            if h13 : ch == 108 then
                              return native_long
                            else
                              if h14 : ch == 76 then
                                return native_long
                              else
                                if h15 : ch == 113 then
                                  return s8
                                else
                                  if h16 : ch == 81 then
                                    return s8
                                  else
                                    if h17 : ch == 102 then
                                      return s4
                                    else
                                      if h18 : ch == 100 then
                                        return s8
                                      else
                                        return z)

def align_offset (offset : Int64) (align : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      if h1 : align ≤ one then
        return offset
      let rem : Int64 := (offset % align)
      if h2 : rem == zero then
        return offset
      return (offset + (align - rem)))

def is_ascii_digit (ch : UInt64) : Bool :=
  (ch ≥ 48 && ch ≤ 57)

def struct_calcsize_bytes (fmt : List UInt64) (native_long : Int64) : Int64 :=
  Id.run
    (do
      let zero : Int64 := 0
      let one : Int64 := 1
      let four : Int64 := 4
      let eight : Int64 := 8
      let ten : Int64 := 10
      let neg1 : Int64 := (zero - one)
      let n : Nat := (fmt).length
      if h1 : n == 0 then
        return zero
      if h2 : (native_long != four && native_long != eight) then
        return neg1
      let mut i : Nat := 0
      let mut mode : Int64 := zero
      let first_ch : UInt64 := fmt[i]!
      let parsed_mode : Int64 := (parse_endian_mode first_ch)
      if h3 : parsed_mode ≥ zero then
        mode := parsed_mode
        i := (i + 1)
      let native_mode : Bool := mode == zero
      let long_sz : Int64 := (if native_mode then native_long else four)
      let mut total : Int64 := zero
      let mut count : Int64 := zero
      let mut has_count : Bool := false
      while i < n do
        let ch : UInt64 := fmt[i]!
        if h4 : (is_struct_ws ch) then
          i := (i + 1)
          continue
        if h5 : (is_ascii_digit ch) then
          let mut d : Int64 := zero
          if h6 : ch == 48 then
            d := 0
          else
            if h7 : ch == 49 then
              d := 1
            else
              if h8 : ch == 50 then
                d := 2
              else
                if h9 : ch == 51 then
                  d := 3
                else
                  if h10 : ch == 52 then
                    d := 4
                  else
                    if h11 : ch == 53 then
                      d := 5
                    else
                      if h12 : ch == 54 then
                        d := 6
                      else
                        if h13 : ch == 55 then
                          d := 7
                        else
                          if h14 : ch == 56 then
                            d := 8
                          else
                            d := 9
          count := ((count * ten) + d)
          has_count := true
          i := (i + 1)
          continue
        let sz : Int64 := (field_size ch long_sz)
        if h15 : sz == zero then
          return neg1
        let al : Int64 := (field_align ch native_mode long_sz)
        if h16 : al ≤ zero then
          return neg1
        let rep : Int64 := (if has_count then count else one)
        count := zero
        has_count := false
        total := (align_offset total al)
        total := (total + (rep * sz))
        i := (i + 1)
      if h17 : has_count then
        return neg1
      return total)

def _mask_u8 (x : UInt64) : UInt64 :=
  (x &&& 255)

def pack_u16_le (v : UInt64) : List UInt64 :=
  [(_mask_u8 v), (_mask_u8 (v >>> 8))]

def pack_u16_be (v : UInt64) : List UInt64 :=
  [(_mask_u8 (v >>> 8)), (_mask_u8 v)]

def unpack_u16_le (bs : List UInt64) (offset : Nat) : UInt64 :=
  Id.run
    (do
      let b0 : UInt64 := (_mask_u8 bs[offset]!)
      let b1 : UInt64 := (_mask_u8 bs[(offset + 1)]!)
      return (b0 ||| (b1 <<< 8)))

def unpack_u16_be (bs : List UInt64) (offset : Nat) : UInt64 :=
  Id.run
    (do
      let b0 : UInt64 := (_mask_u8 bs[offset]!)
      let b1 : UInt64 := (_mask_u8 bs[(offset + 1)]!)
      return ((b0 <<< 8) ||| b1))

def pack_u32_le (v : UInt64) : List UInt64 :=
  [(_mask_u8 v), (_mask_u8 (v >>> 8)), (_mask_u8 (v >>> 16)), (_mask_u8 (v >>> 24))]

def pack_u32_be (v : UInt64) : List UInt64 :=
  [(_mask_u8 (v >>> 24)), (_mask_u8 (v >>> 16)), (_mask_u8 (v >>> 8)), (_mask_u8 v)]

def unpack_u32_le (bs : List UInt64) (offset : Nat) : UInt64 :=
  Id.run
    (do
      let b0 : UInt64 := (_mask_u8 bs[offset]!)
      let b1 : UInt64 := (_mask_u8 bs[(offset + 1)]!)
      let b2 : UInt64 := (_mask_u8 bs[(offset + 2)]!)
      let b3 : UInt64 := (_mask_u8 bs[(offset + 3)]!)
      return (((b0 ||| (b1 <<< 8)) ||| (b2 <<< 16)) ||| (b3 <<< 24)))

def unpack_u32_be (bs : List UInt64) (offset : Nat) : UInt64 :=
  Id.run
    (do
      let b0 : UInt64 := (_mask_u8 bs[offset]!)
      let b1 : UInt64 := (_mask_u8 bs[(offset + 1)]!)
      let b2 : UInt64 := (_mask_u8 bs[(offset + 2)]!)
      let b3 : UInt64 := (_mask_u8 bs[(offset + 3)]!)
      return ((((b0 <<< 24) ||| (b1 <<< 16)) ||| (b2 <<< 8)) ||| b3))

def pack_u64_le (v : UInt64) : List UInt64 :=
  [(_mask_u8 v), (_mask_u8 (v >>> 8)), (_mask_u8 (v >>> 16)), (_mask_u8 (v >>> 24)), (_mask_u8 (v >>> 32)),
    (_mask_u8 (v >>> 40)), (_mask_u8 (v >>> 48)), (_mask_u8 (v >>> 56))]

def pack_u64_be (v : UInt64) : List UInt64 :=
  [(_mask_u8 (v >>> 56)), (_mask_u8 (v >>> 48)), (_mask_u8 (v >>> 40)), (_mask_u8 (v >>> 32)), (_mask_u8 (v >>> 24)),
    (_mask_u8 (v >>> 16)), (_mask_u8 (v >>> 8)), (_mask_u8 v)]

def unpack_u64_le (bs : List UInt64) (offset : Nat) : UInt64 :=
  Id.run
    (do
      let b0 : UInt64 := (_mask_u8 bs[offset]!)
      let b1 : UInt64 := (_mask_u8 bs[(offset + 1)]!)
      let b2 : UInt64 := (_mask_u8 bs[(offset + 2)]!)
      let b3 : UInt64 := (_mask_u8 bs[(offset + 3)]!)
      let b4 : UInt64 := (_mask_u8 bs[(offset + 4)]!)
      let b5 : UInt64 := (_mask_u8 bs[(offset + 5)]!)
      let b6 : UInt64 := (_mask_u8 bs[(offset + 6)]!)
      let b7 : UInt64 := (_mask_u8 bs[(offset + 7)]!)
      return
        (((((((b0 ||| (b1 <<< 8)) ||| (b2 <<< 16)) ||| (b3 <<< 24)) ||| (b4 <<< 32)) ||| (b5 <<< 40)) |||
            (b6 <<< 48)) |||
          (b7 <<< 56)))

def unpack_u64_be (bs : List UInt64) (offset : Nat) : UInt64 :=
  Id.run
    (do
      let b0 : UInt64 := (_mask_u8 bs[offset]!)
      let b1 : UInt64 := (_mask_u8 bs[(offset + 1)]!)
      let b2 : UInt64 := (_mask_u8 bs[(offset + 2)]!)
      let b3 : UInt64 := (_mask_u8 bs[(offset + 3)]!)
      let b4 : UInt64 := (_mask_u8 bs[(offset + 4)]!)
      let b5 : UInt64 := (_mask_u8 bs[(offset + 5)]!)
      let b6 : UInt64 := (_mask_u8 bs[(offset + 6)]!)
      let b7 : UInt64 := (_mask_u8 bs[(offset + 7)]!)
      return
        ((((((((b0 <<< 56) ||| (b1 <<< 48)) ||| (b2 <<< 40)) ||| (b3 <<< 32)) ||| (b4 <<< 24)) ||| (b5 <<< 16)) |||
            (b6 <<< 8)) |||
          b7))

def u8_to_i8 (v : Int64) : Int64 :=
  Id.run
    (do
      let m : Int64 := (v &&& 255)
      let half : Int64 := 128
      let full : Int64 := 256
      return (if m ≥ half then (m - full) else m))

def u16_to_i16 (v : Int64) : Int64 :=
  Id.run
    (do
      let half : Int64 := 32768
      let full : Int64 := 65536
      let m : Int64 := (v % full)
      return (if m ≥ half then (m - full) else m))

def u32_to_i32 (v : Int64) : Int64 :=
  Id.run
    (do
      let one : Int64 := 1
      let half : Int64 := (one <<< 31)
      let full : Int64 := (one <<< 32)
      let m : Int64 := (v % full)
      return (if m ≥ half then (m - full) else m))

theorem lemma_calcsize_native_alignment :
    (((struct_calcsize_bytes [] 8) == 0 && (struct_calcsize_bytes [98, 104, 105] 8) == 8 &&
                            (struct_calcsize_bytes [98, 113, 105] 8) == 20 &&
                          (struct_calcsize_bytes [105, 98] 8) == 5 &&
                        (struct_calcsize_bytes [98, 100] 8) == 16 &&
                      (struct_calcsize_bytes [108] 8) == 8 &&
                    (struct_calcsize_bytes [108] 4) == 4 &&
                  (struct_calcsize_bytes [64, 32, 51, 104] 8) == 6 &&
                (struct_calcsize_bytes [49, 48, 112] 8) == 10 &&
              (struct_calcsize_bytes [48, 105] 8) == 0 &&
            (struct_calcsize_bytes [98, 48, 105] 8) == 4 &&
          (struct_calcsize_bytes [98, 48, 104] 8) == 2 &&
        (struct_calcsize_bytes [98, 48, 115] 8) == 1)) =
      true :=
  by native_decide

theorem lemma_calcsize_standard_packed :
    (((struct_calcsize_bytes [60, 98, 104, 105] 8) == 7 && (struct_calcsize_bytes [62, 98, 113, 105] 8) == 13 &&
            (struct_calcsize_bytes [33, 108, 76] 8) == 8 &&
          (struct_calcsize_bytes [61, 50, 115, 32, 102] 8) == 6 &&
        (struct_calcsize_bytes [60, 63, 99, 120, 66] 8) == 4)) =
      true :=
  by native_decide

theorem lemma_calcsize_invalid_formats :
    (((struct_calcsize_bytes [122] 8) == (0 - 1) && (struct_calcsize_bytes [51] 8) == (0 - 1) &&
            (struct_calcsize_bytes [51, 60, 105] 8) == (0 - 1) &&
          (struct_calcsize_bytes [32, 60, 105] 8) == (0 - 1) &&
        (struct_calcsize_bytes [105] 5) == (0 - 1))) =
      true :=
  by native_decide

theorem lemma_align_offset_rules :
    (((align_offset 0 8) == 0 && (align_offset 1 4) == 4 && (align_offset 4 4) == 4 && (align_offset 5 4) == 8 &&
          (align_offset 5 1) == 5 &&
        (align_offset (align_offset 3 8) 8) == 8)) =
      true :=
  by native_decide

def _check_u16_roundtrip : Bool :=
  Id.run
    (do
      let v : UInt64 := 4660
      let le : List UInt64 := (pack_u16_le v)
      let be : List UInt64 := (pack_u16_be v)
      return
        ((unpack_u16_le le 0) == v && (unpack_u16_be be 0) == v && le[0]! == 52 && le[1]! == 18 && be[0]! == 18 &&
          be[1]! == 52))

def _check_u32_roundtrip : Bool :=
  Id.run
    (do
      let a : UInt64 := 305419
      let b : UInt64 := 123
      let v : UInt64 := ((a <<< 10) ||| b)
      let le : List UInt64 := (pack_u32_le v)
      let be : List UInt64 := (pack_u32_be v)
      return ((unpack_u32_le le 0) == v && (unpack_u32_be be 0) == v && (le).length == 4 && (be).length == 4))

def _check_u64_roundtrip : Bool :=
  Id.run
    (do
      let h1 : UInt64 := 1000
      let h2 : UInt64 := 2000
      let l1 : UInt64 := 3000
      let l2 : UInt64 := 4000
      let hi : UInt64 := ((h1 <<< 16) ||| h2)
      let lo : UInt64 := ((l1 <<< 16) ||| l2)
      let v : UInt64 := ((hi <<< 32) ||| lo)
      let le : List UInt64 := (pack_u64_le v)
      let be : List UInt64 := (pack_u64_be v)
      return ((unpack_u64_le le 0) == v && (unpack_u64_be be 0) == v && (le).length == 8 && (be).length == 8))

def _check_signed_conversions : Bool :=
  Id.run
    (do
      let one : Int64 := 1
      let max_i32 : Int64 := ((one <<< 31) - one)
      let min_i32_u : Int64 := (one <<< 31)
      return
        ((u8_to_i8 0) == 0 && (u8_to_i8 127) == 127 && (u8_to_i8 128) == (0 - 128) && (u8_to_i8 255) == (0 - 1) &&
                  (u16_to_i16 32767) == 32767 &&
                (u16_to_i16 32768) == (0 - 32768) &&
              (u16_to_i16 65535) == (0 - 1) &&
            (u32_to_i32 max_i32) == max_i32 &&
          (u32_to_i32 min_i32_u) == (0 - min_i32_u)))

theorem lemma_u16_roundtrip : (_check_u16_roundtrip) = true := by native_decide

theorem lemma_u32_roundtrip : (_check_u32_roundtrip) = true := by native_decide

theorem lemma_u64_roundtrip : (_check_u64_roundtrip) = true := by native_decide

theorem lemma_signed_conversions : (_check_signed_conversions) = true := by native_decide

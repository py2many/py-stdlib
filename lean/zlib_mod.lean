set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def word32 (hi : UInt64) (lo : UInt64) : UInt64 :=
  Id.run
    (do
      let sixteen : UInt64 := 16
      return ((hi <<< sixteen) ||| lo))

def mask_byte (x : UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := 255
      return (x &&& m))

def mask_u16 (x : UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := 65535
      return (x &&& m))

def zlib_header_valid (cmf : UInt64) (flg : UInt64) : Bool :=
  Id.run
    (do
      let c : UInt64 := (mask_byte cmf)
      let f : UInt64 := (mask_byte flg)
      let m15 : UInt64 := 15
      let s4 : UInt64 := 4
      let s8 : UInt64 := 8
      let d31 : UInt64 := 31
      let cm : UInt64 := (c &&& m15)
      let cinfo : UInt64 := (c >>> s4)
      if h1 : cm != 8 then
        return false
      if h2 : cinfo > 7 then
        return false
      let combined : UInt64 := ((c <<< s8) ||| f)
      if h3 : (combined % d31) != 0 then
        return false
      return true)

def zlib_adler32_update (adler : UInt64) (data : List UInt64) : UInt64 :=
  Id.run
    (do
      let s16 : UInt64 := 16
      let mut s1 : UInt64 := (mask_u16 adler)
      let mut s2 : UInt64 := (mask_u16 (adler >>> s16))
      let mod_val : UInt64 := 65521
      let n : Nat := (data).length
      let mut i : Nat := 0
      while i < n do
        let b : UInt64 := (mask_byte data[i]!)
        s1 := ((s1 + b) % mod_val)
        s2 := ((s2 + s1) % mod_val)
        i := (i + 1)
      return ((s2 <<< s16) ||| s1))

def zlib_adler32 (data : List UInt64) : UInt64 :=
  (zlib_adler32_update 1 data)

def _read_u16_le (buf : List UInt64) (pos : Nat) : UInt64 :=
  Id.run
    (do
      let s8 : UInt64 := 8
      let lo : UInt64 := (mask_byte buf[pos]!)
      let hi : UInt64 := (mask_byte buf[(pos + 1)]!)
      return (lo ||| (hi <<< s8)))

def _read_u32_be (buf : List UInt64) (pos : Nat) : UInt64 :=
  Id.run
    (do
      let s24 : UInt64 := 24
      let s16 : UInt64 := 16
      let s8 : UInt64 := 8
      let b0 : UInt64 := (mask_byte buf[pos]!)
      let b1 : UInt64 := (mask_byte buf[(pos + 1)]!)
      let b2 : UInt64 := (mask_byte buf[(pos + 2)]!)
      let b3 : UInt64 := (mask_byte buf[(pos + 3)]!)
      return ((((b0 <<< s24) ||| (b1 <<< s16)) ||| (b2 <<< s8)) ||| b3))

def zlib_compress_stored (data : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      out := out ++ [120]
      out := out ++ [1]
      let m16 : UInt64 := 65535
      let s8 : UInt64 := 8
      let s16 : UInt64 := 16
      let s24 : UInt64 := 24
      let n : Nat := (data).length
      let mut pos : Nat := 0
      if h1 : n == 0 then
        out := out ++ [1]
        out := out ++ [0]
        out := out ++ [0]
        out := out ++ [(mask_byte m16)]
        out := out ++ [(mask_byte (m16 >>> s8))]
      else
        while pos < n do
          let rem : Nat := (n - pos)
          let mut chunk : Nat := rem
          if h2 : chunk > 65535 then
            chunk := 65535
          let mut is_final : UInt64 := 0
          if h3 : (pos + chunk) ≥ n then
            is_final := 1
          out := out ++ [is_final]
          let mut clen : UInt64 := 0
          let mut k : Nat := 0
          while k < chunk do
            clen := (clen + 1)
            k := (k + 1)
          let nlen : UInt64 := (clen ^^^ m16)
          out := out ++ [(mask_byte clen)]
          out := out ++ [(mask_byte (clen >>> s8))]
          out := out ++ [(mask_byte nlen)]
          out := out ++ [(mask_byte (nlen >>> s8))]
          let mut j : Nat := 0
          while j < chunk do
            out := out ++ [(mask_byte data[(pos + j)]!)]
            j := (j + 1)
          pos := (pos + chunk)
      let checksum : UInt64 := (zlib_adler32 data)
      out := out ++ [(mask_byte (checksum >>> s24))]
      out := out ++ [(mask_byte (checksum >>> s16))]
      out := out ++ [(mask_byte (checksum >>> s8))]
      out := out ++ [(mask_byte checksum)]
      return out)

def zlib_decompress_stored (stream : List UInt64) : List UInt64 :=
  Id.run
    (do
      let slen : Nat := (stream).length
      let mut out : List UInt64 := []
      if h1 : slen < 11 then
        return out
      let cmf : UInt64 := stream[0]!
      let flg : UInt64 := stream[1]!
      if h2 : !((zlib_header_valid cmf flg)) then
        return out
      let m32 : UInt64 := 32
      if h3 : (flg &&& m32) != 0 then
        return out
      let m1 : UInt64 := 1
      let s1 : UInt64 := 1
      let m3 : UInt64 := 3
      let m16 : UInt64 := 65535
      let mut pos : Nat := 2
      let mut done : Bool := false
      while !(done) do
        if h4 : (pos + 5) > slen then
          return []
        let hdr : UInt64 := (mask_byte stream[pos]!)
        pos := (pos + 1)
        let bfinal : UInt64 := (hdr &&& m1)
        let btype : UInt64 := ((hdr >>> s1) &&& m3)
        if h5 : btype != 0 then
          return []
        let clen : UInt64 := (_read_u16_le stream pos)
        let nlen : UInt64 := (_read_u16_le stream (pos + 2))
        pos := (pos + 4)
        if h6 : (clen ^^^ nlen) != m16 then
          return []
        let mut cu : UInt64 := 0
        let mut j : Nat := 0
        while cu < clen do
          if h7 : (pos + j) ≥ slen then
            return []
          out := out ++ [(mask_byte stream[(pos + j)]!)]
          cu := (cu + 1)
          j := (j + 1)
        pos := (pos + j)
        if h8 : bfinal == 1 then
          done := true
      if h9 : (pos + 4) > slen then
        return []
      let expected : UInt64 := (_read_u32_be stream pos)
      let actual : UInt64 := (zlib_adler32 out)
      if h10 : actual != expected then
        return []
      return out)

def deflate_fixed_litlen_bits (sym : UInt64) : UInt64 :=
  Id.run
    (do
      let mut r : UInt64 := 0
      if h1 : sym ≤ 143 then
        r := 8
      else
        if h2 : sym ≤ 255 then
          r := 9
        else
          if h3 : sym ≤ 279 then
            r := 7
          else
            if h4 : sym ≤ 287 then
              r := 8
      return r)

def deflate_len_base (code : UInt64) : UInt64 :=
  Id.run
    (do
      if h1 : code == 257 then
        return 3
      else
        if h2 : code == 258 then
          return 4
        else
          if h3 : code == 259 then
            return 5
          else
            if h4 : code == 260 then
              return 6
            else
              if h5 : code == 261 then
                return 7
              else
                if h6 : code == 262 then
                  return 8
                else
                  if h7 : code == 263 then
                    return 9
                  else
                    if h8 : code == 264 then
                      return 10
                    else
                      if h9 : code == 265 then
                        return 11
                      else
                        if h10 : code == 266 then
                          return 13
                        else
                          if h11 : code == 267 then
                            return 15
                          else
                            if h12 : code == 268 then
                              return 17
                            else
                              if h13 : code == 269 then
                                return 19
                              else
                                if h14 : code == 270 then
                                  return 23
                                else
                                  if h15 : code == 271 then
                                    return 27
                                  else
                                    if h16 : code == 272 then
                                      return 31
                                    else
                                      if h17 : code == 273 then
                                        return 35
                                      else
                                        if h18 : code == 274 then
                                          return 43
                                        else
                                          if h19 : code == 275 then
                                            return 51
                                          else
                                            if h20 : code == 276 then
                                              return 59
                                            else
                                              if h21 : code == 277 then
                                                return 67
                                              else
                                                if h22 : code == 278 then
                                                  return 83
                                                else
                                                  if h23 : code == 279 then
                                                    return 99
                                                  else
                                                    if h24 : code == 280 then
                                                      return 115
                                                    else
                                                      if h25 : code == 281 then
                                                        return 131
                                                      else
                                                        if h26 : code == 282 then
                                                          return 163
                                                        else
                                                          if h27 : code == 283 then
                                                            return 195
                                                          else
                                                            if h28 : code == 284 then
                                                              return 227
                                                            else
                                                              if h29 : code == 285 then
                                                                return 258
                                                              else
                                                                return 0)

def deflate_dist_base (code : UInt64) : UInt64 :=
  Id.run
    (do
      if h1 : code == 0 then
        return 1
      else
        if h2 : code == 1 then
          return 2
        else
          if h3 : code == 2 then
            return 3
          else
            if h4 : code == 3 then
              return 4
            else
              if h5 : code == 4 then
                return 5
              else
                if h6 : code == 5 then
                  return 7
                else
                  if h7 : code == 6 then
                    return 9
                  else
                    if h8 : code == 7 then
                      return 13
                    else
                      if h9 : code == 8 then
                        return 17
                      else
                        if h10 : code == 9 then
                          return 25
                        else
                          if h11 : code == 10 then
                            return 33
                          else
                            if h12 : code == 11 then
                              return 49
                            else
                              if h13 : code == 12 then
                                return 65
                              else
                                if h14 : code == 13 then
                                  return 97
                                else
                                  if h15 : code == 14 then
                                    return 129
                                  else
                                    if h16 : code == 15 then
                                      return 193
                                    else
                                      if h17 : code == 16 then
                                        return 257
                                      else
                                        if h18 : code == 17 then
                                          return 385
                                        else
                                          if h19 : code == 18 then
                                            return 513
                                          else
                                            if h20 : code == 19 then
                                              return 769
                                            else
                                              if h21 : code == 20 then
                                                return 1025
                                              else
                                                if h22 : code == 21 then
                                                  return 1537
                                                else
                                                  if h23 : code == 22 then
                                                    return 2049
                                                  else
                                                    if h24 : code == 23 then
                                                      return 3073
                                                    else
                                                      if h25 : code == 24 then
                                                        return 4097
                                                      else
                                                        if h26 : code == 25 then
                                                          return 6145
                                                        else
                                                          if h27 : code == 26 then
                                                            return 8193
                                                          else
                                                            if h28 : code == 27 then
                                                              return 12289
                                                            else
                                                              if h29 : code == 28 then
                                                                return 16385
                                                              else
                                                                if h30 : code == 29 then
                                                                  return 24577
                                                                else
                                                                  return 0)

def _bytes_eq (a : List UInt64) (b : List UInt64) : Bool :=
  Id.run
    (do
      if h1 : (a).length != (b).length then
        return false
      for i in (List.range (a).length) do
        if h2 : a[i]! != b[i]! then
          return false
      return true)

def check_header_valid : Bool :=
  Id.run
    (do
      let c1 : Bool := (zlib_header_valid 120 1)
      let c2 : Bool := (zlib_header_valid 120 156)
      let c3 : Bool := (zlib_header_valid 120 218)
      let c4 : Bool := !((zlib_header_valid 120 0))
      let c5 : Bool := !((zlib_header_valid 121 1))
      let c6 : Bool := !((zlib_header_valid 136 0))
      let c7 : Bool := (((120 * 256) + 1) % 31) == 0
      let c8 : Bool := (((120 * 256) + 156) % 31) == 0
      let c9 : Bool := (((120 * 256) + 218) % 31) == 0
      return (c1 && c2 && c3 && c4 && c5 && c6 && c7 && c8 && c9))

def check_adler32_wikipedia : Bool :=
  Id.run
    (do
      let wiki : List UInt64 := [87, 105, 107, 105, 112, 101, 100, 105, 97]
      let expected : UInt64 := (word32 4582 920)
      let c1 : Bool := (zlib_adler32 wiki) == expected
      let c2 : Bool := (zlib_adler32 []) == 1
      return (c1 && c2))

def check_stored_roundtrip : Bool :=
  Id.run
    (do
      let sample : List UInt64 := [104, 101, 108, 108, 111]
      let enc : List UInt64 := (zlib_compress_stored sample)
      let dec : List UInt64 := (zlib_decompress_stored enc)
      let c1 : Bool := (_bytes_eq sample dec)
      let enc_empty : List UInt64 := (zlib_compress_stored [])
      let dec_empty : List UInt64 := (zlib_decompress_stored enc_empty)
      let c2 : Bool := (dec_empty).length == 0
      let c3 : Bool := (zlib_header_valid enc[0]! enc[1]!)
      return (c1 && c2 && c3))

def check_fixed_huffman_tables : Bool :=
  Id.run
    (do
      let b0 : Bool := (deflate_fixed_litlen_bits 0) == 8
      let b1 : Bool := (deflate_fixed_litlen_bits 143) == 8
      let b2 : Bool := (deflate_fixed_litlen_bits 144) == 9
      let b3 : Bool := (deflate_fixed_litlen_bits 255) == 9
      let b4 : Bool := (deflate_fixed_litlen_bits 256) == 7
      let b5 : Bool := (deflate_fixed_litlen_bits 279) == 7
      let b6 : Bool := (deflate_fixed_litlen_bits 280) == 8
      let b7 : Bool := (deflate_fixed_litlen_bits 287) == 8
      let l1 : Bool := (deflate_len_base 257) == 3
      let l2 : Bool := (deflate_len_base 285) == 258
      let d1 : Bool := (deflate_dist_base 0) == 1
      let d2 : Bool := (deflate_dist_base 29) == 24577
      return (b0 && b1 && b2 && b3 && b4 && b5 && b6 && b7 && l1 && l2 && d1 && d2))

theorem lemma_zlib_header_valid : (check_header_valid) = true := by native_decide

theorem lemma_adler32_wikipedia : (check_adler32_wikipedia) = true := by native_decide

theorem lemma_stored_roundtrip : (check_stored_roundtrip) = true := by native_decide

theorem lemma_fixed_huffman_tables : (check_fixed_huffman_tables) = true := by native_decide

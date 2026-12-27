set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def B64Idx :=
  { i : Nat // 0 ≤ i ∧ i < 64 }

def B32Idx :=
  { i : Nat // 0 ≤ i ∧ i < 32 }

def word32 (hi : UInt64) (lo : UInt64) : UInt64 :=
  ((hi <<< 16) ||| lo)

def mask32_val : UInt64 :=
  (word32 65535 65535)

def mask_byte (x : UInt64) : UInt64 :=
  (x &&& 255)

def mask32 (x : UInt64) : UInt64 :=
  (x &&& mask32_val)

def _bytes_eq (a : List UInt64) (b : List UInt64) : Bool :=
  Id.run
    (do
      if h1 : (a).length != (b).length then
        return false
      for i in (List.range (a).length) do
        if h2 : a[i]! != b[i]! then
          return false
      return true)

def b64_encode_char (idx : UInt64) (urlsafe : Bool) : UInt64 :=
  Id.run
    (do
      let v : UInt64 := (idx &&& 63)
      let mut res : UInt64 := 47
      if h1 : v < 26 then
        res := (65 + v)
      else
        if h2 : v < 52 then
          res := (97 + (v - 26))
        else
          if h3 : v < 62 then
            res := (48 + (v - 52))
          else
            if h4 : v == 62 then
              if h5 : urlsafe then
                res := 45
              else
                res := 43
            else
              if h6 : urlsafe then
                res := 95
              else
                res := 47
      return res)

def b64_decode_char (ch : UInt64) (urlsafe : Bool) : UInt64 :=
  Id.run
    (do
      let c : UInt64 := (mask_byte ch)
      let mut res : UInt64 := 255
      if h1 : (c ≥ 65 && c ≤ 90) then
        res := (c - 65)
      else
        if h2 : (c ≥ 97 && c ≤ 122) then
          res := ((c - 97) + 26)
        else
          if h3 : (c ≥ 48 && c ≤ 57) then
            res := ((c - 48) + 52)
          else
            if h4 : c == 61 then
              res := 64
            else
              if h5 : urlsafe then
                if h6 : c == 45 then
                  res := 62
                else
                  if h7 : c == 95 then
                    res := 63
              else
                if h8 : c == 43 then
                  res := 62
                else
                  if h9 : c == 47 then
                    res := 63
      return res)

def b64_encode_bytes (data : List UInt64) (urlsafe : Bool) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let n : Nat := (data).length
      let mut i : Nat := 0
      while i < n do
        let b0 : UInt64 := (mask_byte data[i]!)
        let rem : Nat := (n - i)
        if h1 : rem ≥ 3 then
          let b1 : UInt64 := (mask_byte data[(i + 1)]!)
          let b2 : UInt64 := (mask_byte data[(i + 2)]!)
          let triple : UInt64 := (((b0 <<< 16) ||| (b1 <<< 8)) ||| b2)
          out := out ++ [(b64_encode_char ((triple >>> 18) &&& 63) urlsafe)]
          out := out ++ [(b64_encode_char ((triple >>> 12) &&& 63) urlsafe)]
          out := out ++ [(b64_encode_char ((triple >>> 6) &&& 63) urlsafe)]
          out := out ++ [(b64_encode_char (triple &&& 63) urlsafe)]
        else
          if h2 : rem == 2 then
            let b1_2 : UInt64 := (mask_byte data[(i + 1)]!)
            let pair : UInt64 := ((b0 <<< 16) ||| (b1_2 <<< 8))
            out := out ++ [(b64_encode_char ((pair >>> 18) &&& 63) urlsafe)]
            out := out ++ [(b64_encode_char ((pair >>> 12) &&& 63) urlsafe)]
            out := out ++ [(b64_encode_char ((pair >>> 6) &&& 63) urlsafe)]
            out := out ++ [61]
          else
            let single : UInt64 := (b0 <<< 16)
            out := out ++ [(b64_encode_char ((single >>> 18) &&& 63) urlsafe)]
            out := out ++ [(b64_encode_char ((single >>> 12) &&& 63) urlsafe)]
            out := out ++ [61]
            out := out ++ [61]
        i := (i + 3)
      return out)

def b64_decode_bytes (data : List UInt64) (urlsafe : Bool) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let n : Nat := (data).length
      if h1 : (n % 4) != 0 then
        return out
      let mut i : Nat := 0
      while i < n do
        let c0 : UInt64 := (b64_decode_char data[i]! urlsafe)
        let c1 : UInt64 := (b64_decode_char data[(i + 1)]! urlsafe)
        let c2 : UInt64 := (b64_decode_char data[(i + 2)]! urlsafe)
        let c3 : UInt64 := (b64_decode_char data[(i + 3)]! urlsafe)
        if h2 : (c0 ≥ 64 || c1 ≥ 64) then
          return []
        if h3 : c2 == 64 then
          if h4 : c3 != 64 then
            return []
          let v1 : UInt64 := ((c0 <<< 18) ||| (c1 <<< 12))
          out := out ++ [(mask_byte (v1 >>> 16))]
        else
          if h5 : c3 == 64 then
            if h6 : c2 ≥ 64 then
              return []
            let v2 : UInt64 := (((c0 <<< 18) ||| (c1 <<< 12)) ||| (c2 <<< 6))
            out := out ++ [(mask_byte (v2 >>> 16))]
            out := out ++ [(mask_byte (v2 >>> 8))]
          else
            if h7 : (c2 ≥ 64 || c3 ≥ 64) then
              return []
            let v3 : UInt64 := ((((c0 <<< 18) ||| (c1 <<< 12)) ||| (c2 <<< 6)) ||| c3)
            out := out ++ [(mask_byte (v3 >>> 16))]
            out := out ++ [(mask_byte (v3 >>> 8))]
            out := out ++ [(mask_byte v3)]
        i := (i + 4)
      return out)

def b32_encode_char (idx : UInt64) : UInt64 :=
  Id.run
    (do
      let v : UInt64 := (idx &&& 31)
      if h1 : v < 26 then
        return (65 + v)
      return (50 + (v - 26)))

def b32_decode_char (ch : UInt64) : UInt64 :=
  Id.run
    (do
      let c : UInt64 := (mask_byte ch)
      let mut res : UInt64 := 255
      if h1 : (c ≥ 65 && c ≤ 90) then
        res := (c - 65)
      else
        if h2 : (c ≥ 50 && c ≤ 55) then
          res := ((c - 50) + 26)
        else
          if h3 : c == 61 then
            res := 64
      return res)

def b32_encode_bytes (data : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let n : Nat := (data).length
      let mut i : Nat := 0
      while i < n do
        let rem : Nat := (n - i)
        let b0 : UInt64 := (mask_byte data[i]!)
        let mut b1 : UInt64 := 0
        let mut b2 : UInt64 := 0
        let mut b3 : UInt64 := 0
        let mut b4 : UInt64 := 0
        if h1 : rem ≥ 2 then
          b1 := (mask_byte data[(i + 1)]!)
        if h2 : rem ≥ 3 then
          b2 := (mask_byte data[(i + 2)]!)
        if h3 : rem ≥ 4 then
          b3 := (mask_byte data[(i + 3)]!)
        if h4 : rem ≥ 5 then
          b4 := (mask_byte data[(i + 4)]!)
        let bits : UInt64 := (((((b0 <<< 32) ||| (b1 <<< 24)) ||| (b2 <<< 16)) ||| (b3 <<< 8)) ||| b4)
        if h5 : rem ≥ 5 then
          out := out ++ [(b32_encode_char ((bits >>> 35) &&& 31))]
          out := out ++ [(b32_encode_char ((bits >>> 30) &&& 31))]
          out := out ++ [(b32_encode_char ((bits >>> 25) &&& 31))]
          out := out ++ [(b32_encode_char ((bits >>> 20) &&& 31))]
          out := out ++ [(b32_encode_char ((bits >>> 15) &&& 31))]
          out := out ++ [(b32_encode_char ((bits >>> 10) &&& 31))]
          out := out ++ [(b32_encode_char ((bits >>> 5) &&& 31))]
          out := out ++ [(b32_encode_char (bits &&& 31))]
        else
          if h6 : rem == 4 then
            out := out ++ [(b32_encode_char ((bits >>> 35) &&& 31))]
            out := out ++ [(b32_encode_char ((bits >>> 30) &&& 31))]
            out := out ++ [(b32_encode_char ((bits >>> 25) &&& 31))]
            out := out ++ [(b32_encode_char ((bits >>> 20) &&& 31))]
            out := out ++ [(b32_encode_char ((bits >>> 15) &&& 31))]
            out := out ++ [(b32_encode_char ((bits >>> 10) &&& 31))]
            out := out ++ [(b32_encode_char ((bits >>> 5) &&& 31))]
            out := out ++ [61]
          else
            if h7 : rem == 3 then
              out := out ++ [(b32_encode_char ((bits >>> 35) &&& 31))]
              out := out ++ [(b32_encode_char ((bits >>> 30) &&& 31))]
              out := out ++ [(b32_encode_char ((bits >>> 25) &&& 31))]
              out := out ++ [(b32_encode_char ((bits >>> 20) &&& 31))]
              out := out ++ [(b32_encode_char ((bits >>> 15) &&& 31))]
              out := out ++ [61]
              out := out ++ [61]
              out := out ++ [61]
            else
              if h8 : rem == 2 then
                out := out ++ [(b32_encode_char ((bits >>> 35) &&& 31))]
                out := out ++ [(b32_encode_char ((bits >>> 30) &&& 31))]
                out := out ++ [(b32_encode_char ((bits >>> 25) &&& 31))]
                out := out ++ [(b32_encode_char ((bits >>> 20) &&& 31))]
                out := out ++ [61]
                out := out ++ [61]
                out := out ++ [61]
                out := out ++ [61]
              else
                out := out ++ [(b32_encode_char ((bits >>> 35) &&& 31))]
                out := out ++ [(b32_encode_char ((bits >>> 30) &&& 31))]
                out := out ++ [61]
                out := out ++ [61]
                out := out ++ [61]
                out := out ++ [61]
                out := out ++ [61]
                out := out ++ [61]
        i := (i + 5)
      return out)

def b32_decode_bytes (data : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let n : Nat := (data).length
      if h1 : (n % 8) != 0 then
        return out
      let mut i : Nat := 0
      while i < n do
        let c0 : UInt64 := (b32_decode_char data[i]!)
        let c1 : UInt64 := (b32_decode_char data[(i + 1)]!)
        let c2 : UInt64 := (b32_decode_char data[(i + 2)]!)
        let c3 : UInt64 := (b32_decode_char data[(i + 3)]!)
        let c4 : UInt64 := (b32_decode_char data[(i + 4)]!)
        let c5 : UInt64 := (b32_decode_char data[(i + 5)]!)
        let c6 : UInt64 := (b32_decode_char data[(i + 6)]!)
        let c7 : UInt64 := (b32_decode_char data[(i + 7)]!)
        if h2 : (c0 ≥ 32 || c1 ≥ 32) then
          return []
        let mut pad : Nat := 0
        if h3 : c2 == 64 then
          if h4 : (c3 != 64 || c4 != 64 || c5 != 64 || c6 != 64 || c7 != 64) then
            return []
          pad := 6
        else
          if h5 : c4 == 64 then
            if h6 : (c2 ≥ 32 || c3 ≥ 32) then
              return []
            if h7 : (c5 != 64 || c6 != 64 || c7 != 64) then
              return []
            pad := 4
          else
            if h8 : c5 == 64 then
              if h9 : (c2 ≥ 32 || c3 ≥ 32 || c4 ≥ 32) then
                return []
              if h10 : (c6 != 64 || c7 != 64) then
                return []
              pad := 3
            else
              if h11 : c7 == 64 then
                if h12 : (c2 ≥ 32 || c3 ≥ 32 || c4 ≥ 32 || c5 ≥ 32 || c6 ≥ 32) then
                  return []
                pad := 1
              else
                if h13 : (c2 ≥ 32 || c3 ≥ 32 || c4 ≥ 32 || c5 ≥ 32 || c6 ≥ 32 || c7 ≥ 32) then
                  return []
                pad := 0
        let v0 : UInt64 := c0
        let v1 : UInt64 := c1
        let mut v2 : UInt64 := 0
        let mut v3 : UInt64 := 0
        let mut v4 : UInt64 := 0
        let mut v5 : UInt64 := 0
        let mut v6 : UInt64 := 0
        let mut v7 : UInt64 := 0
        if h14 : c2 < 32 then
          v2 := c2
        if h15 : c3 < 32 then
          v3 := c3
        if h16 : c4 < 32 then
          v4 := c4
        if h17 : c5 < 32 then
          v5 := c5
        if h18 : c6 < 32 then
          v6 := c6
        if h19 : c7 < 32 then
          v7 := c7
        let bits : UInt64 :=
          ((((((((v0 <<< 35) ||| (v1 <<< 30)) ||| (v2 <<< 25)) ||| (v3 <<< 20)) ||| (v4 <<< 15)) ||| (v5 <<< 10)) |||
              (v6 <<< 5)) |||
            v7)
        out := out ++ [(mask_byte (bits >>> 32))]
        if h20 : pad ≤ 4 then
          out := out ++ [(mask_byte (bits >>> 24))]
        if h21 : pad ≤ 3 then
          out := out ++ [(mask_byte (bits >>> 16))]
        if h22 : pad ≤ 1 then
          out := out ++ [(mask_byte (bits >>> 8))]
        if h23 : pad == 0 then
          out := out ++ [(mask_byte bits)]
        i := (i + 8)
      return out)

def hex_nibble_encode (n : UInt64) : UInt64 :=
  Id.run
    (do
      let v : UInt64 := (n &&& 15)
      if h1 : v < 10 then
        return (48 + v)
      return (97 + (v - 10)))

def hex_nibble_decode (ch : UInt64) : UInt64 :=
  Id.run
    (do
      let c : UInt64 := (mask_byte ch)
      let mut res : UInt64 := 255
      if h1 : (c ≥ 48 && c ≤ 57) then
        res := (c - 48)
      else
        if h2 : (c ≥ 97 && c ≤ 102) then
          res := ((c - 97) + 10)
        else
          if h3 : (c ≥ 65 && c ≤ 70) then
            res := ((c - 65) + 10)
      return res)

def hex_encode_bytes (data : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      for b in data do
        let v : UInt64 := (mask_byte b)
        out := out ++ [(hex_nibble_encode (v >>> 4))]
        out := out ++ [(hex_nibble_encode (v &&& 15))]
      return out)

def hex_decode_bytes (data : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let n : Nat := (data).length
      if h1 : (n % 2) != 0 then
        return out
      let mut i : Nat := 0
      while i < n do
        let hi : UInt64 := (hex_nibble_decode data[i]!)
        let lo : UInt64 := (hex_nibble_decode data[(i + 1)]!)
        if h2 : (hi ≥ 16 || lo ≥ 16) then
          return []
        out := out ++ [((hi <<< 4) ||| lo)]
        i := (i + 2)
      return out)

def crc32_poly : UInt64 :=
  (word32 60856 33568)

def crc32_byte_step (crc : UInt64) (b : UInt64) : UInt64 :=
  Id.run
    (do
      let poly : UInt64 := crc32_poly
      let m : UInt64 := mask32_val
      let mut c : UInt64 := ((crc ^^^ (mask_byte b)) &&& m)
      for _ in (List.range 8) do
        if h1 : (c &&& 1) != 0 then
          c := (((c >>> 1) ^^^ poly) &&& m)
        else
          c := ((c >>> 1) &&& m)
      return c)

def crc32_update (value : UInt64) (data : List UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := mask32_val
      let mut c : UInt64 := ((value &&& m) ^^^ m)
      for b in data do
        c := (crc32_byte_step c b)
      return ((c ^^^ m) &&& m))

def adler32_update (value : UInt64) (data : List UInt64) : UInt64 :=
  Id.run
    (do
      let mod_val : UInt64 := 65521
      let mut a : UInt64 := (value &&& 65535)
      let mut b : UInt64 := ((value >>> 16) &&& 65535)
      for byte_val in data do
        a := ((a + (mask_byte byte_val)) % mod_val)
        b := ((b + a) % mod_val)
      return (mask32 ((b <<< 16) ||| a)))

def check_b64_rfc4648 : Bool :=
  Id.run
    (do
      let src : List UInt64 := [102, 111, 111, 98, 97, 114]
      let enc : List UInt64 := [90, 109, 57, 118, 89, 109, 70, 121]
      if h1 : !((_bytes_eq (b64_encode_bytes src false) enc)) then
        return false
      if h2 : !((_bytes_eq (b64_decode_bytes enc false) src)) then
        return false
      if h3 : !((_bytes_eq (b64_encode_bytes [102] false) [90, 103, 61, 61])) then
        return false
      if h4 : !((_bytes_eq (b64_decode_bytes [90, 103, 61, 61] false) [102])) then
        return false
      if h5 : !((_bytes_eq (b64_encode_bytes [102, 111] false) [90, 109, 56, 61])) then
        return false
      if h6 : !((_bytes_eq (b64_decode_bytes [90, 109, 56, 61] false) [102, 111])) then
        return false
      let u_src : List UInt64 := [251, 255, 254]
      let u_enc : List UInt64 := [45, 95, 95, 45]
      return ((_bytes_eq (b64_encode_bytes u_src true) u_enc) && (_bytes_eq (b64_decode_bytes u_enc true) u_src)))

def check_b32_rfc4648 : Bool :=
  Id.run
    (do
      if h1 : !((_bytes_eq (b32_encode_bytes [102]) [77, 89, 61, 61, 61, 61, 61, 61])) then
        return false
      if h2 : !((_bytes_eq (b32_decode_bytes [77, 89, 61, 61, 61, 61, 61, 61]) [102])) then
        return false
      let src : List UInt64 := [102, 111, 111, 98, 97, 114]
      let enc : List UInt64 := [77, 90, 88, 87, 54, 89, 84, 66, 79, 73, 61, 61, 61, 61, 61, 61]
      return ((_bytes_eq (b32_encode_bytes src) enc) && (_bytes_eq (b32_decode_bytes enc) src)))

def check_hex_roundtrip : Bool :=
  Id.run
    (do
      let src : List UInt64 := [0, 15, 165, 222, 173, 255]
      let enc : List UInt64 := [48, 48, 48, 102, 97, 53, 100, 101, 97, 100, 102, 102]
      return ((_bytes_eq (hex_encode_bytes src) enc) && (_bytes_eq (hex_decode_bytes enc) src)))

def check_crc32_vector : Bool :=
  Id.run
    (do
      let msg : List UInt64 := [49, 50, 51, 52, 53, 54, 55, 56, 57]
      return (crc32_update 0 msg) == (word32 52212 14630))

def check_adler32_vector : Bool :=
  Id.run
    (do
      let msg : List UInt64 := [87, 105, 107, 105, 112, 101, 100, 105, 97]
      return (adler32_update 1 msg) == (word32 4582 920))

theorem lemma_b64_encode_decode_rfc4648 : (check_b64_rfc4648) = true := by native_decide

theorem lemma_b32_encode_decode_rfc4648 : (check_b32_rfc4648) = true := by native_decide

theorem lemma_hex_roundtrip : (check_hex_roundtrip) = true := by native_decide

theorem lemma_crc32_123456789 : (check_crc32_vector) = true := by native_decide

theorem lemma_adler32_wikipedia : (check_adler32_vector) = true := by native_decide

set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def PrefixLen :=
  { p : Nat // 0 ≤ p ∧ p ≤ 32 }

def _bytes_eq (a : List UInt64) (b : List UInt64) : Bool :=
  Id.run
    (do
      if h1 : (a).length != (b).length then
        return false
      for i in (List.range (a).length) do
        if h2 : a[i]! != b[i]! then
          return false
      return true)

def _contains_u64 (xs : List UInt64) (target : UInt64) : Bool :=
  Id.run
    (do
      for i in (List.range (xs).length) do
        if h1 : xs[i]! == target then
          return true
      return false)

def mask_byte (x : UInt64) : UInt64 :=
  (x &&& 255)

def mask_nibble (x : UInt64) : UInt64 :=
  (x &&& 15)

def mask32_val : UInt64 :=
  Id.run
    (do
      let hi : UInt64 := 65535
      let lo : UInt64 := 65535
      return ((hi <<< 16) ||| lo))

def ipv4_u32 (a : UInt64) (b : UInt64) (c : UInt64) (d : UInt64) : UInt64 :=
  ((((a <<< 24) ||| (b <<< 16)) ||| (c <<< 8)) ||| d)

def ipv4_invalid_val : UInt64 :=
  Id.run
    (do
      let one : UInt64 := 1
      return (one <<< 32))

def is_unreserved_byte (b : UInt64) : Bool :=
  Id.run
    (do
      let c : UInt64 := (mask_byte b)
      if h1 : (c ≥ 65 && c ≤ 90) then
        return true
      if h2 : (c ≥ 97 && c ≤ 122) then
        return true
      if h3 : (c ≥ 48 && c ≤ 57) then
        return true
      if h4 : c == 45 then
        return true
      if h5 : c == 46 then
        return true
      if h6 : c == 95 then
        return true
      if h7 : c == 126 then
        return true
      return false)

def url_hex_upper (n : UInt64) : UInt64 :=
  Id.run
    (do
      let v : UInt64 := (mask_nibble n)
      if h1 : v < 10 then
        return (48 + v)
      return (55 + v))

def url_hex_val (b : UInt64) : UInt64 :=
  Id.run
    (do
      let c : UInt64 := (mask_byte b)
      let mut res : UInt64 := 255
      if h1 : (c ≥ 48 && c ≤ 57) then
        res := (c - 48)
      else
        if h2 : (c ≥ 65 && c ≤ 70) then
          res := ((c - 65) + 10)
        else
          if h3 : (c ≥ 97 && c ≤ 102) then
            res := ((c - 97) + 10)
      return res)

def url_quote_bytes (data : List UInt64) (safe_bytes : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      for i in (List.range (data).length) do
        let b : UInt64 := (mask_byte data[i]!)
        if h1 : ((is_unreserved_byte b) || (_contains_u64 safe_bytes b)) then
          out := out ++ [b]
        else
          out := out ++ [37]
          out := out ++ [(url_hex_upper (mask_nibble (b >>> 4)))]
          out := out ++ [(url_hex_upper (mask_nibble b))]
      return out)

def url_unquote_bytes (data : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let n : Nat := (data).length
      let mut i : Nat := 0
      while i < n do
        let b : UInt64 := (mask_byte data[i]!)
        if h1 : (b == 37 && (i + 2) < n) then
          let hi : UInt64 := (url_hex_val data[(i + 1)]!)
          let lo : UInt64 := (url_hex_val data[(i + 2)]!)
          if h2 : (hi < 16 && lo < 16) then
            out := out ++ [((hi <<< 4) ||| lo)]
            i := (i + 3)
            continue
        out := out ++ [b]
        i := (i + 1)
      return out)

def ipv4_mask32 (x : UInt64) : UInt64 :=
  (x &&& mask32_val)

def ipv4_parse_u32 (data : List UInt64) : UInt64 :=
  Id.run
    (do
      let invalid : UInt64 := ipv4_invalid_val
      let n : Nat := (data).length
      if h1 : (n < 7 || n > 15) then
        return invalid
      let mut result : UInt64 := 0
      let mut octets : Nat := 0
      let mut i : Nat := 0
      while i < n do
        if h2 : octets ≥ 4 then
          return invalid
        let first : UInt64 := (mask_byte data[i]!)
        if h3 : (first < 48 || first > 57) then
          return invalid
        let mut digits : Nat := 0
        let mut val : UInt64 := 0
        while i < n do
          let ch : UInt64 := (mask_byte data[i]!)
          if h4 : ch == 46 then
            break
          if h5 : (ch < 48 || ch > 57) then
            return invalid
          if h6 : (digits == 1 && first == 48) then
            return invalid
          if h7 : digits ≥ 3 then
            return invalid
          val := ((val * 10) + (ch - 48))
          digits := (digits + 1)
          i := (i + 1)
        if h8 : (digits == 0 || val > 255) then
          return invalid
        result := (ipv4_mask32 ((result <<< 8) ||| val))
        octets := (octets + 1)
        if h9 : i < n then
          if h10 : data[i]! != 46 then
            return invalid
          i := (i + 1)
          if h11 : i == n then
            return invalid
      if h12 : octets != 4 then
        return invalid
      return result)

def _append_octet_bytes (out : List UInt64) (v : UInt64) : List UInt64 :=
  Id.run
    (do
      let mut res : List UInt64 := []
      for i in (List.range (out).length) do
        res := res ++ [out[i]!]
      let val : UInt64 := (mask_byte v)
      if h1 : val ≥ 100 then
        res := res ++ [(48 + (val / 100))]
        res := res ++ [(48 + ((val / 10) % 10))]
        res := res ++ [(48 + (val % 10))]
      else
        if h2 : val ≥ 10 then
          res := res ++ [(48 + (val / 10))]
          res := res ++ [(48 + (val % 10))]
        else
          res := res ++ [(48 + val)]
      return res)

def ipv4_format_bytes (addr : UInt64) : List UInt64 :=
  Id.run
    (do
      let a : UInt64 := (ipv4_mask32 addr)
      let mut out : List UInt64 := []
      out := (_append_octet_bytes out (mask_byte (a >>> 24)))
      out := out ++ [46]
      out := (_append_octet_bytes out (mask_byte (a >>> 16)))
      out := out ++ [46]
      out := (_append_octet_bytes out (mask_byte (a >>> 8)))
      out := out ++ [46]
      out := (_append_octet_bytes out (mask_byte a))
      return out)

def ipv4_prefix_mask (plen : UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := mask32_val
      let mut res : UInt64 := 0
      if h1 : plen == 0 then
        res := 0
      else
        if h2 : plen ≥ 32 then
          res := m
        else
          let shift : UInt64 := (32 - plen)
          res := (ipv4_mask32 (m <<< shift))
      return res)

def ipv4_hostmask (plen : UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := mask32_val
      let p : UInt64 := (ipv4_prefix_mask plen)
      return (p ^^^ m))

def ipv4_in_network (addr : UInt64) (net_addr : UInt64) (plen : UInt64) : Bool :=
  Id.run
    (do
      let mask : UInt64 := (ipv4_prefix_mask plen)
      return ((ipv4_mask32 addr) &&& mask) == ((ipv4_mask32 net_addr) &&& mask))

def ipv4_is_loopback (addr : UInt64) : Bool :=
  (ipv4_in_network addr (ipv4_u32 127 0 0 0) 8)

def ipv4_is_multicast (addr : UInt64) : Bool :=
  (ipv4_in_network addr (ipv4_u32 224 0 0 0) 4)

def ipv4_is_private (addr : UInt64) : Bool :=
  Id.run
    (do
      let a : UInt64 := (ipv4_mask32 addr)
      if h1 : (a == (ipv4_u32 192 0 0 9) || a == (ipv4_u32 192 0 0 10)) then
        return false
      if h2 : (ipv4_in_network a (ipv4_u32 0 0 0 0) 8) then
        return true
      if h3 : (ipv4_in_network a (ipv4_u32 10 0 0 0) 8) then
        return true
      if h4 : (ipv4_in_network a (ipv4_u32 127 0 0 0) 8) then
        return true
      if h5 : (ipv4_in_network a (ipv4_u32 169 254 0 0) 16) then
        return true
      if h6 : (ipv4_in_network a (ipv4_u32 172 16 0 0) 12) then
        return true
      if h7 : (ipv4_in_network a (ipv4_u32 192 0 0 0) 24) then
        return true
      if h8 : (ipv4_in_network a (ipv4_u32 192 0 0 170) 31) then
        return true
      if h9 : (ipv4_in_network a (ipv4_u32 192 0 2 0) 24) then
        return true
      if h10 : (ipv4_in_network a (ipv4_u32 192 168 0 0) 16) then
        return true
      if h11 : (ipv4_in_network a (ipv4_u32 198 18 0 0) 15) then
        return true
      if h12 : (ipv4_in_network a (ipv4_u32 198 51 100 0) 24) then
        return true
      if h13 : (ipv4_in_network a (ipv4_u32 203 0 113 0) 24) then
        return true
      if h14 : (ipv4_in_network a (ipv4_u32 240 0 0 0) 4) then
        return true
      if h15 : a == mask32_val then
        return true
      return false)

def ipv4_is_global (addr : UInt64) : Bool :=
  Id.run
    (do
      let a : UInt64 := (ipv4_mask32 addr)
      if h1 : (ipv4_in_network a (ipv4_u32 100 64 0 0) 10) then
        return false
      return !((ipv4_is_private a)))

def _check_url_hex_roundtrip : Bool :=
  Id.run
    (do
      let mut i : UInt64 := 0
      while i < 16 do
        if h1 : (url_hex_val (url_hex_upper i)) != i then
          return false
        i := (i + 1)
      return true)

def _check_url_quote_unquote_roundtrip : Bool :=
  Id.run
    (do
      let s1 : List UInt64 := [104, 101, 108, 108, 111, 32, 119, 111, 114, 108, 100]
      let s2 : List UInt64 := [47, 97, 37, 98, 63, 99, 61, 49, 38, 100]
      let s3 : List UInt64 := [0, 127, 128, 255, 65, 90, 97, 122, 48, 57, 45, 46, 95, 126]
      let q1 : List UInt64 := (url_quote_bytes s1 [])
      let q2 : List UInt64 := (url_quote_bytes s2 [47])
      let q3 : List UInt64 := (url_quote_bytes s3 [])
      return
        ((_bytes_eq (url_unquote_bytes q1) s1) && (_bytes_eq (url_unquote_bytes q2) s2) &&
            (_bytes_eq (url_unquote_bytes q3) s3) &&
          (_bytes_eq (url_quote_bytes [47, 32, 97] [47]) [47, 37, 50, 48, 97])))

def _check_ipv4_roundtrips : Bool :=
  Id.run
    (do
      let a0 : UInt64 := (ipv4_u32 0 0 0 0)
      let a1 : UInt64 := (ipv4_u32 127 0 0 1)
      let a2 : UInt64 := (ipv4_u32 192 168 1 42)
      let a3 : UInt64 := (ipv4_u32 10 0 0 1)
      let a4 : UInt64 := (ipv4_u32 255 255 255 255)
      return
        ((ipv4_parse_u32 (ipv4_format_bytes a0)) == a0 && (ipv4_parse_u32 (ipv4_format_bytes a1)) == a1 &&
              (ipv4_parse_u32 (ipv4_format_bytes a2)) == a2 &&
            (ipv4_parse_u32 (ipv4_format_bytes a3)) == a3 &&
          (ipv4_parse_u32 (ipv4_format_bytes a4)) == a4))

def _check_ipv4_invalid : Bool :=
  Id.run
    (do
      let inv : UInt64 := ipv4_invalid_val
      let leading_zero : List UInt64 := [48, 49, 46, 50, 46, 51, 46, 52]
      let overflow : List UInt64 := [50, 53, 54, 46, 48, 46, 48, 46, 49]
      let short_addr : List UInt64 := [49, 46, 50, 46, 51]
      let trailing_dot : List UInt64 := [49, 46, 50, 46, 51, 46, 52, 46]
      let non_digit : List UInt64 := [49, 46, 50, 46, 51, 46, 97]
      return
        ((ipv4_parse_u32 []) == inv && (ipv4_parse_u32 leading_zero) == inv && (ipv4_parse_u32 overflow) == inv &&
              (ipv4_parse_u32 short_addr) == inv &&
            (ipv4_parse_u32 trailing_dot) == inv &&
          (ipv4_parse_u32 non_digit) == inv))

theorem lemma_url_unreserved_ascii :
    (((is_unreserved_byte 65) && (is_unreserved_byte 122) && (is_unreserved_byte 48) && (is_unreserved_byte 45) &&
              (is_unreserved_byte 126) &&
            !((is_unreserved_byte 32)) &&
          !((is_unreserved_byte 47)) &&
        !((is_unreserved_byte 37)))) =
      true :=
  by native_decide

theorem lemma_url_hex_roundtrip : (_check_url_hex_roundtrip) = true := by native_decide

theorem lemma_url_quote_unquote_roundtrip : (_check_url_quote_unquote_roundtrip) = true := by native_decide

theorem lemma_ipv4_parse_format_roundtrip : (_check_ipv4_roundtrips) = true := by native_decide

theorem lemma_ipv4_parse_invalid : (_check_ipv4_invalid) = true := by native_decide

def _check_ipv4_prefix_mask_bounds : Bool :=
  Id.run
    (do
      let m : UInt64 := mask32_val
      let p24 : UInt64 := (ipv4_prefix_mask 24)
      let h24 : UInt64 := (ipv4_hostmask 24)
      return
        ((ipv4_prefix_mask 0) == 0 && (ipv4_prefix_mask 8) == (ipv4_u32 255 0 0 0) &&
                    (ipv4_prefix_mask 16) == (ipv4_u32 255 255 0 0) &&
                  p24 == (ipv4_u32 255 255 255 0) &&
                (ipv4_prefix_mask 25) == (ipv4_u32 255 255 255 128) &&
              (ipv4_prefix_mask 32) == m &&
            h24 == 255 &&
          (p24 ^^^ h24) == m))

theorem lemma_ipv4_prefix_mask_bounds : (_check_ipv4_prefix_mask_bounds) = true := by native_decide

theorem lemma_ipv4_in_network :
    (((ipv4_in_network (ipv4_u32 192 168 1 5) (ipv4_u32 192 168 1 0) 24) &&
            !((ipv4_in_network (ipv4_u32 192 168 2 5) (ipv4_u32 192 168 1 0) 24)) &&
          (ipv4_in_network (ipv4_u32 8 8 8 8) 0 0) &&
        (ipv4_in_network (ipv4_u32 127 0 0 1) (ipv4_u32 127 0 0 1) 32))) =
      true :=
  by native_decide

theorem lemma_ipv4_classification :
    (((ipv4_is_loopback (ipv4_u32 127 0 0 1)) && (ipv4_is_private (ipv4_u32 10 0 0 1)) &&
                      (ipv4_is_private (ipv4_u32 192 168 1 1)) &&
                    (ipv4_is_private (ipv4_u32 172 16 0 1)) &&
                  !((ipv4_is_private (ipv4_u32 8 8 8 8))) &&
                !((ipv4_is_private (ipv4_u32 192 0 0 9))) &&
              (ipv4_is_global (ipv4_u32 8 8 8 8)) &&
            !((ipv4_is_global (ipv4_u32 100 64 0 1))) &&
          (ipv4_is_multicast (ipv4_u32 224 0 0 1)) &&
        !((ipv4_is_multicast (ipv4_u32 8 8 8 8))))) =
      true :=
  by native_decide

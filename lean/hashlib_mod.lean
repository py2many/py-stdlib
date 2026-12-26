set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def Shift32 :=
  { s : Nat // 0 ≤ s ∧ s < 32 }

def word32 (hi : UInt64) (lo : UInt64) : UInt64 :=
  ((hi <<< 16) ||| lo)

def mask32_val : UInt64 :=
  (word32 65535 65535)

def byte_mask_val : UInt64 :=
  (word32 0 255)

def mask_byte (x : UInt64) : UInt64 :=
  (x &&& byte_mask_val)

def mask32 (x : UInt64) : UInt64 :=
  (x &&& mask32_val)

def add32 (a : UInt64) (b : UInt64) : UInt64 :=
  ((a + b) &&& mask32_val)

def rotr32 (x : UInt64) (n : UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := mask32_val
      let v : UInt64 := (x &&& m)
      let s : UInt64 := (n &&& 31)
      if h1 : s == 0 then
        return v
      else
        return (((v >>> s) ||| (v <<< (32 - s))) &&& m))

def ch (x : UInt64) (y : UInt64) (z : UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := mask32_val
      return (((x &&& y) ^^^ ((x ^^^ m) &&& z)) &&& m))

def maj (x : UInt64) (y : UInt64) (z : UInt64) : UInt64 :=
  Id.run
    (do
      let m : UInt64 := mask32_val
      return ((((x &&& y) ^^^ (x &&& z)) ^^^ (y &&& z)) &&& m))

def big_sigma0 (x : UInt64) : UInt64 :=
  ((((rotr32 x 2) ^^^ (rotr32 x 13)) ^^^ (rotr32 x 22)) &&& mask32_val)

def big_sigma1 (x : UInt64) : UInt64 :=
  ((((rotr32 x 6) ^^^ (rotr32 x 11)) ^^^ (rotr32 x 25)) &&& mask32_val)

def small_sigma0 (x : UInt64) : UInt64 :=
  Id.run
    (do
      let v : UInt64 := (mask32 x)
      return ((((rotr32 v 7) ^^^ (rotr32 v 18)) ^^^ (v >>> 3)) &&& mask32_val))

def small_sigma1 (x : UInt64) : UInt64 :=
  Id.run
    (do
      let v : UInt64 := (mask32 x)
      return ((((rotr32 v 17) ^^^ (rotr32 v 19)) ^^^ (v >>> 10)) &&& mask32_val))

def sha256_init : List UInt64 :=
  [(word32 27145 58983), (word32 47975 44677), (word32 15470 62322), (word32 42319 62778), (word32 20750 21119),
    (word32 39685 26764), (word32 8067 55723), (word32 23520 52505)]

def sha256_k : List UInt64 :=
  [(word32 17034 12184), (word32 28983 17553), (word32 46528 64463), (word32 59829 56229), (word32 14678 49755),
    (word32 23025 4593), (word32 37439 33444), (word32 43804 24277), (word32 55303 43672), (word32 4739 23297),
    (word32 9265 34238), (word32 21772 32195), (word32 29374 23924), (word32 32990 45566), (word32 39900 1703),
    (word32 49563 61812), (word32 58523 27073), (word32 61374 18310), (word32 4033 40390), (word32 9228 41420),
    (word32 11753 11375), (word32 19060 33962), (word32 23728 43484), (word32 30457 35034), (word32 38974 20818),
    (word32 43057 50797), (word32 45059 10184), (word32 48985 32711), (word32 50912 3059), (word32 54695 37191),
    (word32 1738 25425), (word32 5161 10599), (word32 10167 2693), (word32 11803 8504), (word32 19756 28156),
    (word32 21304 3347), (word32 25866 29524), (word32 30314 2747), (word32 33218 51502), (word32 37490 11397),
    (word32 41663 59553), (word32 43034 26187), (word32 49739 35696), (word32 51052 20899), (word32 53650 59417),
    (word32 54937 1572), (word32 62478 13701), (word32 4202 41072), (word32 6564 49430), (word32 7735 27656),
    (word32 10056 30540), (word32 13488 48309), (word32 14620 3251), (word32 20184 43594), (word32 23452 51791),
    (word32 26670 28659), (word32 29839 33518), (word32 30885 25455), (word32 33992 30740), (word32 36039 520),
    (word32 37054 65530), (word32 42064 27883), (word32 48889 41975), (word32 50801 30962)]

def sha256_schedule (block_bytes : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut w : List UInt64 := []
      let mut i : Nat := 0
      while i < 16 do
        let b0 : UInt64 := (mask_byte block_bytes[(i * 4)]!)
        let b1 : UInt64 := (mask_byte block_bytes[((i * 4) + 1)]!)
        let b2 : UInt64 := (mask_byte block_bytes[((i * 4) + 2)]!)
        let b3 : UInt64 := (mask_byte block_bytes[((i * 4) + 3)]!)
        let val : UInt64 := ((((b0 <<< 24) ||| (b1 <<< 16)) ||| (b2 <<< 8)) ||| b3)
        w := w ++ [val]
        i := (i + 1)
      let mut j : Nat := 16
      while j < 64 do
        let s0 : UInt64 := (small_sigma0 w[(j - 15)]!)
        let s1 : UInt64 := (small_sigma1 w[(j - 2)]!)
        let next_w : UInt64 := (add32 (add32 w[(j - 16)]! s0) (add32 w[(j - 7)]! s1))
        w := w ++ [next_w]
        j := (j + 1)
      return w)

def sha256_compress (state : List UInt64) (block_bytes : List UInt64) : List UInt64 :=
  Id.run
    (do
      let k : List UInt64 := sha256_k
      let w : List UInt64 := (sha256_schedule block_bytes)
      let mut a : UInt64 := state[0]!
      let mut b : UInt64 := state[1]!
      let mut c : UInt64 := state[2]!
      let mut d : UInt64 := state[3]!
      let mut e : UInt64 := state[4]!
      let mut f : UInt64 := state[5]!
      let mut g : UInt64 := state[6]!
      let mut h : UInt64 := state[7]!
      let mut i : Nat := 0
      while i < 64 do
        let ki : UInt64 := (mask32 k[i]!)
        let wi : UInt64 := (mask32 w[i]!)
        let t1 : UInt64 := (add32 (add32 (add32 h (big_sigma1 e)) (ch e f g)) (add32 ki wi))
        let t2 : UInt64 := (add32 (big_sigma0 a) (maj a b c))
        h := g
        g := f
        f := e
        e := (add32 d t1)
        d := c
        c := b
        b := a
        a := (add32 t1 t2)
        i := (i + 1)
      return
        [(add32 state[0]! a), (add32 state[1]! b), (add32 state[2]! c), (add32 state[3]! d), (add32 state[4]! e),
          (add32 state[5]! f), (add32 state[6]! g), (add32 state[7]! h)])

def sha256_pad (msg : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let mut i : Nat := 0
      let n : Nat := (msg).length
      let mut mlen : UInt64 := 0
      let one : UInt64 := (word32 0 1)
      while i < n do
        out := out ++ [(mask_byte msg[i]!)]
        mlen := (mlen + one)
        i := (i + 1)
      out := out ++ [128]
      while ((out).length % 64) != 56 do
        out := out ++ [0]
      let bit_len_lo : UInt64 := (mask32 (mlen * 8))
      let bit_len_hi : UInt64 := (mask32 (mlen >>> 29))
      out := out ++ [(mask_byte (bit_len_hi >>> 24))]
      out := out ++ [(mask_byte (bit_len_hi >>> 16))]
      out := out ++ [(mask_byte (bit_len_hi >>> 8))]
      out := out ++ [(mask_byte bit_len_hi)]
      out := out ++ [(mask_byte (bit_len_lo >>> 24))]
      out := out ++ [(mask_byte (bit_len_lo >>> 16))]
      out := out ++ [(mask_byte (bit_len_lo >>> 8))]
      out := out ++ [(mask_byte bit_len_lo)]
      return out)

def sha256_state_to_bytes (state : List UInt64) : List UInt64 :=
  Id.run
    (do
      let mut out : List UInt64 := []
      let mut i : Nat := 0
      while i < 8 do
        let word : UInt64 := (mask32 state[i]!)
        out := out ++ [(mask_byte (word >>> 24))]
        out := out ++ [(mask_byte (word >>> 16))]
        out := out ++ [(mask_byte (word >>> 8))]
        out := out ++ [(mask_byte word)]
        i := (i + 1)
      return out)

def sha256_digest_bytes (msg : List UInt64) : List UInt64 :=
  Id.run
    (do
      let padded : List UInt64 := (sha256_pad msg)
      let mut state : List UInt64 := sha256_init
      let mut offset : Nat := 0
      let total : Nat := (padded).length
      while offset < total do
        let mut block : List UInt64 := []
        let mut j : Nat := 0
        while j < 64 do
          block := block ++ [padded[(offset + j)]!]
          j := (j + 1)
        state := (sha256_compress state block)
        offset := (offset + 64)
      return (sha256_state_to_bytes state))

def check_rotr_roundtrip : Bool :=
  Id.run
    (do
      let v : UInt64 := (word32 222 173)
      return (rotr32 (rotr32 v 13) 19) == v)

def check_k_len_and_bounds : Bool :=
  Id.run
    (do
      let k : List UInt64 := sha256_k
      return ((k).length == 64 && k[0]! == (word32 17034 12184) && k[63]! == (word32 50801 30962)))

def check_sha256_empty_nist : Bool :=
  Id.run
    (do
      let d : List UInt64 := (sha256_digest_bytes [])
      let expected : List UInt64 :=
        [227, 176, 196, 66, 152, 252, 28, 20, 154, 251, 244, 200, 153, 111, 185, 36, 39, 174, 65, 228, 100, 155, 147,
          76, 164, 149, 153, 27, 120, 82, 184, 85]
      if h1 : (d).length != 32 then
        return false
      let mut i : Nat := 0
      while i < 32 do
        if h2 : d[i]! != expected[i]! then
          return false
        i := (i + 1)
      return true)

def check_sha256_abc_nist : Bool :=
  Id.run
    (do
      let d : List UInt64 := (sha256_digest_bytes [97, 98, 99])
      let expected : List UInt64 :=
        [186, 120, 22, 191, 143, 1, 207, 234, 65, 65, 64, 222, 93, 174, 34, 35, 176, 3, 97, 163, 150, 23, 122, 156, 180,
          16, 255, 97, 242, 0, 21, 173]
      if h1 : (d).length != 32 then
        return false
      let mut i : Nat := 0
      while i < 32 do
        if h2 : d[i]! != expected[i]! then
          return false
        i := (i + 1)
      return true)

theorem lemma_rotr_identity : ((rotr32 (word32 4660 22136) 0) == (word32 4660 22136)) = true := by native_decide

theorem lemma_rotr_roundtrip : (check_rotr_roundtrip) = true := by native_decide

theorem lemma_k_len_and_bounds : (check_k_len_and_bounds) = true := by native_decide

theorem lemma_ch_maj_ops :
    (((ch (word32 65535 0) (word32 43690 4369) (word32 8738 21845)) == (word32 43690 21845) && (maj 7 3 5) == 7)) =
      true :=
  by native_decide

theorem lemma_sha256_empty_nist : (check_sha256_empty_nist) = true := by native_decide

theorem lemma_sha256_abc_nist : (check_sha256_abc_nist) = true := by native_decide

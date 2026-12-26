set_option linter.unusedVariables false

def ByteVal :=
  { b : Nat // 0 ≤ b ∧ b ≤ 255 }

def OpCode :=
  { op : Nat // 0 ≤ op ∧ op ≤ 15 }

def StateId :=
  { s : Nat // s ≥ 0 }

def OP_MATCH : Nat :=
  0

def OP_LIT : Nat :=
  1

def OP_ANY : Nat :=
  2

def OP_SPLIT : Nat :=
  3

def OP_JMP : Nat :=
  4

def OP_ANCHOR_START : Nat :=
  5

def OP_ANCHOR_END : Nat :=
  6

def OP_CLASS_DIGIT : Nat :=
  7

def OP_CLASS_NDIGIT : Nat :=
  8

def OP_CLASS_WORD : Nat :=
  9

def OP_CLASS_NWORD : Nat :=
  10

def OP_CLASS_SPACE : Nat :=
  11

def OP_CLASS_NSPACE : Nat :=
  12

def OP_CHARSET : Nat :=
  13

def OP_NCHARSET : Nat :=
  14

def TOK_LIT : Nat :=
  1

def TOK_ANY : Nat :=
  2

def TOK_ANCHOR_START : Nat :=
  5

def TOK_ANCHOR_END : Nat :=
  6

def TOK_DIGIT : Nat :=
  7

def TOK_NDIGIT : Nat :=
  8

def TOK_WORD : Nat :=
  9

def TOK_NWORD : Nat :=
  10

def TOK_SPACE : Nat :=
  11

def TOK_NSPACE : Nat :=
  12

def TOK_CHARSET : Nat :=
  13

def TOK_NCHARSET : Nat :=
  14

def TOK_EPS : Nat :=
  15

def TOK_LPAREN : Nat :=
  20

def TOK_RPAREN : Nat :=
  21

def TOK_ALT : Nat :=
  22

def TOK_CONCAT : Nat :=
  23

def TOK_STAR : Nat :=
  24

def TOK_PLUS : Nat :=
  25

def TOK_QMARK : Nat :=
  26

def MAX_REPEAT : Nat :=
  1000

def MAX_STATES : Nat :=
  16384

def _trunc_list (xs : List Nat) (new_len : Nat) : List Nat :=
  Id.run
    (do
      let limit : Nat := (if new_len ≤ (xs).length then new_len else (xs).length)
      return ((List.range limit)).map (fun i => xs[i]!))

def _tok_triple (tag : Nat) (a1 : Nat) (a2 : Nat) : List Nat :=
  [tag, a1, a2]

def _state_entry (op : Nat) (a1 : Nat) (a2 : Nat) (o1 : Nat) (o2 : Nat) : List Nat :=
  [op, a1, a2, o1, o2]

def _invalid_nfa : List Nat :=
  [0, 0, 0, 0]

def is_valid_nfa (nfa : List Nat) : Bool :=
  Id.run
    (do
      if h1 : (nfa).length < 4 then
        return false
      return nfa[0]! == 1)

def nfa_state_count (nfa : List Nat) (pre : (nfa).length ≥ 4) : { r : Nat // (r ≥ 0) } :=
  Id.run
    (do
      let cnt : Nat := nfa[1]!
      let ret : { r : Nat // (r ≥ 0) } :=
        (⟨cnt, by
          (try simp_all) <;>
            (first
              | omega
              | decide
              | grind)⟩);
      return ret)

def is_valid_state_id (s : Nat) (num_states : Nat) (pre : num_states ≥ 0) : Bool :=
  (s ≥ 1 && s ≤ num_states)

def is_digit (ch : Nat) : Bool :=
  (ch ≥ 48 && ch ≤ 57)

def is_ascii_upper (ch : Nat) : Bool :=
  (ch ≥ 65 && ch ≤ 90)

def is_ascii_lower (ch : Nat) : Bool :=
  (ch ≥ 97 && ch ≤ 122)

def is_word_char (ch : Nat) : Bool :=
  Id.run
    (do
      if h1 : ch == 95 then
        return true
      else
        return ((is_digit ch) || (is_ascii_upper ch) || (is_ascii_lower ch)))

def is_space_char (ch : Nat) : Bool :=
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
            if h4 : ch == 13 then
              return true
            else
              if h5 : ch == 11 then
                return true
              else
                if h6 : ch == 12 then
                  return true
                else
                  return false)

def is_valid_opcode (op : Nat) : { r : Bool // (r = (op ≤ 14)) } :=
  ⟨op ≤ 14, by
    (try simp_all) <;>
      (first
        | omega
        | decide
        | grind)⟩

def _escape_char_code (ch : Nat) : Nat :=
  Id.run
    (do
      if h1 : ch == 110 then
        return 10
      else
        if h2 : ch == 114 then
          return 13
        else
          if h3 : ch == 116 then
            return 9
          else
            if h4 : ch == 102 then
              return 12
            else
              if h5 : ch == 118 then
                return 11
              else
                if h6 : ch == 48 then
                  return 0
                else
                  return ch)

def _shorthand_tag (ch : Nat) : Nat :=
  Id.run
    (do
      if h1 : ch == 100 then
        return TOK_DIGIT
      else
        if h2 : ch == 68 then
          return TOK_NDIGIT
        else
          if h3 : ch == 119 then
            return TOK_WORD
          else
            if h4 : ch == 87 then
              return TOK_NWORD
            else
              if h5 : ch == 115 then
                return TOK_SPACE
              else
                if h6 : ch == 83 then
                  return TOK_NSPACE
                else
                  return 0)

def _shorthand_cset_kind (ch : Nat) : Nat :=
  Id.run
    (do
      if h1 : ch == 100 then
        return 1
      else
        if h2 : ch == 68 then
          return 2
        else
          if h3 : ch == 119 then
            return 3
          else
            if h4 : ch == 87 then
              return 4
            else
              if h5 : ch == 115 then
                return 5
              else
                if h6 : ch == 83 then
                  return 6
                else
                  return 0)

def _is_quantifier_start (ch : Nat) : Bool :=
  Id.run
    (do
      if h1 : ch == 42 then
        return true
      else
        if h2 : ch == 43 then
          return true
        else
          if h3 : ch == 63 then
            return true
          else
            if h4 : ch == 123 then
              return true
            else
              return false)

def _lex_char_kind (c : Nat) : Nat :=
  Id.run
    (do
      if h1 : c == 92 then
        return 1
      else
        if h2 : c == 91 then
          return 2
        else
          if h3 : c == 40 then
            return 3
          else
            if h4 : c == 41 then
              return 4
            else
              if h5 : c == 124 then
                return 5
              else
                if h6 : c == 42 then
                  return 6
                else
                  if h7 : c == 43 then
                    return 6
                  else
                    if h8 : c == 63 then
                      return 6
                    else
                      if h9 : c == 123 then
                        return 6
                      else
                        return 0)

def _is_atom_tag (tag : Nat) : Bool :=
  (tag ≥ 1 && tag ≤ 15)

def _tok_prec (tag : Nat) : Nat :=
  Id.run
    (do
      if h1 : tag == 22 then
        return 1
      else
        if h2 : tag == 23 then
          return 2
        else
          return 0)

def _match_cset_item (kind : Nat) (lo : Nat) (hi : Nat) (ch : Nat) : Bool :=
  Id.run
    (do
      if h1 : kind == 0 then
        return (ch ≥ lo && ch ≤ hi)
      else
        if h2 : kind == 1 then
          return (is_digit ch)
        else
          if h3 : kind == 2 then
            return !((is_digit ch))
          else
            if h4 : kind == 3 then
              return (is_word_char ch)
            else
              if h5 : kind == 4 then
                return !((is_word_char ch))
              else
                if h6 : kind == 5 then
                  return (is_space_char ch)
                else
                  if h7 : kind == 6 then
                    return !((is_space_char ch))
                  else
                    return false)

def _match_charset (nfa : List Nat) (cbase : Nat) (start_off : Nat) (byte_len : Nat) (ch : Nat) : Bool :=
  Id.run
    (do
      let mut k : Nat := 0
      while (k + 2) < byte_len do
        let idx : Nat := ((cbase + start_off) + k)
        let kind : Nat := nfa[idx]!
        let lo : Nat := nfa[(idx + 1)]!
        let hi : Nat := nfa[(idx + 2)]!
        if h1 : (_match_cset_item kind lo hi ch) then
          return true
        k := (k + 3)
      return false)

def _state_matches_char (nfa : List Nat) (cbase : Nat) (off : Nat) (ch : Nat) : Bool :=
  Id.run
    (do
      let op : Nat := nfa[off]!
      if h1 : op == 1 then
        return ch == nfa[(off + 1)]!
      else
        if h2 : op == 2 then
          if h3 : ch == 10 then
            return false
          else
            return true
        else
          if h4 : op == 7 then
            return (is_digit ch)
          else
            if h5 : op == 8 then
              return !((is_digit ch))
            else
              if h6 : op == 9 then
                return (is_word_char ch)
              else
                if h7 : op == 10 then
                  return !((is_word_char ch))
                else
                  if h8 : op == 11 then
                    return (is_space_char ch)
                  else
                    if h9 : op == 12 then
                      return !((is_space_char ch))
                    else
                      if h10 : op == 13 then
                        return (_match_charset nfa cbase nfa[(off + 1)]! nfa[(off + 2)]! ch)
                      else
                        if h11 : op == 14 then
                          return !((_match_charset nfa cbase nfa[(off + 1)]! nfa[(off + 2)]! ch))
                        else
                          return false)

def _parse_class_hi (pattern : List Nat) (i : Nat) (lo : Nat) : List Nat :=
  Id.run
    (do
      let n : Nat := (pattern).length
      let hi_c : Nat := pattern[(i + 1)]!
      if h1 : hi_c == 92 then
        if h2 : (i + 2) ≥ n then
          return [0, 0, 0, 0, 0]
        if h3 : (_shorthand_cset_kind pattern[(i + 2)]!) != 0 then
          return [1, 0, 0, lo, lo]
        let hi_esc : Nat := (_escape_char_code pattern[(i + 2)]!)
        if h4 : hi_esc < lo then
          return [0, 0, 0, 0, 0]
        return [1, 3, 0, lo, hi_esc]
      if h5 : hi_c < lo then
        return [0, 0, 0, 0, 0]
      return [1, 2, 0, lo, hi_c])

def _parse_char_class (pattern : List Nat) (start_i : Nat) : List Nat :=
  Id.run
    (do
      let n : Nat := (pattern).length
      let mut i : Nat := (start_i + 1)
      let mut negated : Nat := 0
      let mut added : List Nat := []
      if h1 : (i < n && pattern[i]! == 94) then
        negated := 1
        i := i + 1
      if h2 : i ≥ n then
        return [0, i, 0, 0]
      let mut first : Bool := true
      let mut closed : Bool := false
      while i < n do
        let c : Nat := pattern[i]!
        if h3 : (c == 93 && !(first)) then
          closed := true
          i := i + 1
          break
        first := false
        let mut lo : Nat := c
        if h4 : c == 92 then
          if h5 : (i + 1) ≥ n then
            return [0, i, 0, 0]
          let nxt : Nat := pattern[(i + 1)]!
          let sk : Nat := (_shorthand_cset_kind nxt)
          if h6 : sk != 0 then
            for v in (_tok_triple sk 0 0) do
              added := added ++ [v]
            i := i + 2
            continue
          lo := (_escape_char_code nxt)
          i := i + 2
        else
          i := i + 1
        if h7 : ((i + 1) < n && pattern[i]! == 45 && pattern[(i + 1)]! != 93) then
          let hr : List Nat := (_parse_class_hi pattern i lo)
          if h8 : hr[0]! == 0 then
            return [0, i, 0, 0]
          for v in (_tok_triple hr[2]! hr[3]! hr[4]!) do
            added := added ++ [v]
          i := i + hr[1]!
        else
          for v in (_tok_triple 0 lo lo) do
            added := added ++ [v]
      if h9 : !(closed) then
        return [0, i, 0, 0]
      let mut res : List Nat := [1, i, negated, (added).length]
      for k in (List.range (added).length) do
        res := res ++ [added[k]!]
      return res)

def _parse_brace_quant (pattern : List Nat) (start_i : Nat) : List Nat :=
  Id.run
    (do
      let n_pat : Nat := (pattern).length
      let mut i : Nat := (start_i + 1)
      if h1 : i ≥ n_pat then
        return [0, i, 0, 0, 0]
      let mut saw_m : Bool := false
      let mut m : Nat := 0
      while (i < n_pat && (is_digit pattern[i]!)) do
        saw_m := true
        let d_m : Nat := pattern[i]!
        m := ((m * 10) + (d_m - 48))
        if h2 : m > MAX_REPEAT then
          return [0, i, 0, 0, 0]
        i := i + 1
      if h3 : i ≥ n_pat then
        return [0, i, 0, 0, 0]
      if h4 : pattern[i]! == 125 then
        if h5 : !(saw_m) then
          return [0, i, 0, 0, 0]
        return [1, (i + 1), m, m, 0]
      if h6 : pattern[i]! != 44 then
        return [0, i, 0, 0, 0]
      i := i + 1
      let mut saw_n : Bool := false
      let mut max_n : Nat := 0
      while (i < n_pat && (is_digit pattern[i]!)) do
        saw_n := true
        let d_n : Nat := pattern[i]!
        max_n := ((max_n * 10) + (d_n - 48))
        if h7 : max_n > MAX_REPEAT then
          return [0, i, 0, 0, 0]
        i := i + 1
      if h8 : i ≥ n_pat then
        return [0, i, 0, 0, 0]
      if h9 : pattern[i]! != 125 then
        return [0, i, 0, 0, 0]
      let mode : Nat := ((if saw_m then 2 else 0) + (if saw_n then 1 else 0))
      if h10 : mode == 3 then
        return (if max_n ≥ m then [1, (i + 1), m, max_n, 0] else [0, i, 0, 0, 0])
      else
        if h11 : mode == 2 then
          return [1, (i + 1), m, 0, 1]
        else
          if h12 : mode == 1 then
            return [1, (i + 1), 0, max_n, 0]
          else
            return [0, i, 0, 0, 0])

def _build_repeat_slice (toks : List Nat) (atom_start : Nat) (atom_end : Nat) (m : Nat) (max_n : Nat)
    (unbounded : Nat) : List Nat :=
  Id.run
    (do
      let atom : List Nat := ((List.range' atom_start (atom_end - atom_start))).map (fun k => toks[k]!)
      if h1 : (m == 0 && unbounded == 0 && max_n == 0) then
        return [TOK_LPAREN, 0, 0, TOK_EPS, 0, 0, TOK_RPAREN, 0, 0]
      let mut out : List Nat := [TOK_LPAREN, 0, 0]
      let mut wrote : Bool := false
      for _r in (List.range m) do
        if h2 : wrote then
          for v in (_tok_triple TOK_CONCAT 0 0) do
            out := out ++ [v]
        for j in (List.range (atom).length) do
          out := out ++ [atom[j]!]
        wrote := true
      if h3 : unbounded == 1 then
        if h4 : wrote then
          for v in (_tok_triple TOK_CONCAT 0 0) do
            out := out ++ [v]
        for j2 in (List.range (atom).length) do
          out := out ++ [atom[j2]!]
        for v in (_tok_triple TOK_STAR 0 0) do
          out := out ++ [v]
      else
        let opt_count : Nat := (max_n - m)
        for _q in (List.range opt_count) do
          if h5 : wrote then
            for v in (_tok_triple TOK_CONCAT 0 0) do
              out := out ++ [v]
          for j3 in (List.range (atom).length) do
            out := out ++ [atom[j3]!]
          for v in (_tok_triple TOK_QMARK 0 0) do
            out := out ++ [v]
          wrote := true
      for v in (_tok_triple TOK_RPAREN 0 0) do
        out := out ++ [v]
      return out)

def _shunting_yard (toks : List Nat) (tlen : Nat) : List Nat :=
  Id.run
    (do
      let mut post : List Nat := []
      let mut op_stack : List Nat := []
      let mut osp : Nat := 0
      let mut ti : Nat := 0
      while (ti + 2) < tlen do
        let tag : Nat := toks[ti]!
        let a1 : Nat := toks[(ti + 1)]!
        let a2 : Nat := toks[(ti + 2)]!
        ti := ti + 3
        if h1 : (_is_atom_tag tag) then
          for v in (_tok_triple tag a1 a2) do
            post := post ++ [v]
          continue
        let tok_kind : Nat :=
          (if tag == 20 then 1
          else
            (if tag == 21 then 2
            else
              (if tag == 22 then 3
              else
                (if tag == 23 then 3
                else (if tag == 24 then 4 else (if tag == 25 then 4 else (if tag == 26 then 4 else 0)))))))
        if h2 : tok_kind == 4 then
          for v in (_tok_triple tag 0 0) do
            post := post ++ [v]
          continue
        if h3 : tok_kind == 1 then
          if h4 : osp < (op_stack).length then
            op_stack := op_stack.set osp TOK_LPAREN
          else
            op_stack := op_stack ++ [TOK_LPAREN]
          osp := osp + 1
          continue
        if h5 : tok_kind == 2 then
          while osp > 0 do
            osp := osp - 1
            let top : Nat := op_stack[osp]!
            if h6 : top == TOK_LPAREN then
              break
            for v in (_tok_triple top 0 0) do
              post := post ++ [v]
          continue
        if h7 : tok_kind == 3 then
          let p_cur : Nat := (_tok_prec tag)
          while osp > 0 do
            let top2 : Nat := op_stack[(osp - 1)]!
            if h8 : top2 == TOK_LPAREN then
              break
            if h9 : (_tok_prec top2) ≥ p_cur then
              osp := osp - 1
              for v in (_tok_triple top2 0 0) do
                post := post ++ [v]
            else
              break
          if h10 : osp < (op_stack).length then
            op_stack := op_stack.set osp tag
          else
            op_stack := op_stack ++ [tag]
          osp := osp + 1
          continue
      while osp > 0 do
        osp := osp - 1
        let top3 : Nat := op_stack[osp]!
        if h11 : top3 == TOK_LPAREN then
          return []
        for v in (_tok_triple top3 0 0) do
          post := post ++ [v]
      return post)

def _build_nfa (post : List Nat) (cset : List Nat) : List Nat :=
  Id.run
    (do
      let mut states : List Nat := []
      let mut num_states : Nat := 0
      let mut frag_s : List Nat := []
      let mut frag_e : List Nat := []
      let mut fsp : Nat := 0
      let mut pi : Nat := 0
      let plen : Nat := (post).length
      while (pi + 2) < plen do
        let ptag : Nat := post[pi]!
        let pa1 : Nat := post[(pi + 1)]!
        let pa2 : Nat := post[(pi + 2)]!
        pi := pi + 3
        if h1 : (num_states + 4) > MAX_STATES then
          return _invalid_nfa
        if h2 : (_is_atom_tag ptag) then
          let op_emit : Nat := (if ptag == 15 then OP_JMP else ptag)
          num_states := num_states + 1
          let sid : Nat := num_states
          for v in (_state_entry op_emit pa1 pa2 0 0) do
            states := states ++ [v]
          if h3 : fsp < (frag_s).length then
            frag_s := frag_s.set fsp sid
            frag_e := frag_e.set fsp sid
          else
            frag_s := frag_s ++ [sid]
            frag_e := frag_e ++ [sid]
          fsp := fsp + 1
          continue
        if h4 : ptag == TOK_CONCAT then
          if h5 : fsp < 2 then
            return _invalid_nfa
          let s2 : Nat := frag_s[(fsp - 1)]!
          let e2 : Nat := frag_e[(fsp - 1)]!
          let s1 : Nat := frag_s[(fsp - 2)]!
          let mut e1 : Nat := frag_e[(fsp - 2)]!
          fsp := fsp - 2
          states := states.set (((e1 - 1) * 5) + 3) s2
          frag_s := frag_s.set fsp s1
          frag_e := frag_e.set fsp e2
          fsp := fsp + 1
          continue
        if h6 : ptag == TOK_ALT then
          if h7 : fsp < 2 then
            return _invalid_nfa
          let s2a : Nat := frag_s[(fsp - 1)]!
          let mut e2a : Nat := frag_e[(fsp - 1)]!
          let s1a : Nat := frag_s[(fsp - 2)]!
          let mut e1a : Nat := frag_e[(fsp - 2)]!
          fsp := fsp - 2
          let sp : Nat := (num_states + 1)
          let jn : Nat := (num_states + 2)
          num_states := num_states + 2
          for v in (_state_entry OP_SPLIT 0 0 s1a s2a) do
            states := states ++ [v]
          for v in (_state_entry OP_JMP 0 0 0 0) do
            states := states ++ [v]
          states := states.set (((e1a - 1) * 5) + 3) jn
          states := states.set (((e2a - 1) * 5) + 3) jn
          frag_s := frag_s.set fsp sp
          frag_e := frag_e.set fsp jn
          fsp := fsp + 1
          continue
        if h8 : fsp < 1 then
          return _invalid_nfa
        let s1u : Nat := frag_s[(fsp - 1)]!
        let mut e1u : Nat := frag_e[(fsp - 1)]!
        fsp := fsp - 1
        let sp_u : Nat := (num_states + 1)
        let jn_u : Nat := (num_states + 2)
        num_states := num_states + 2
        for v in (_state_entry OP_SPLIT 0 0 s1u jn_u) do
          states := states ++ [v]
        for v in (_state_entry OP_JMP 0 0 0 0) do
          states := states ++ [v]
        let valid_u : Nat := (if ptag == 24 then 1 else (if ptag == 25 then 1 else (if ptag == 26 then 1 else 0)))
        if h9 : valid_u == 0 then
          return _invalid_nfa
        let patch_tgt : Nat := (if ptag == 26 then jn_u else sp_u)
        let push_s : Nat := (if ptag == 25 then s1u else sp_u)
        states := states.set (((e1u - 1) * 5) + 3) patch_tgt
        frag_s := frag_s.set fsp push_s
        frag_e := frag_e.set fsp jn_u
        fsp := fsp + 1
      if h10 : fsp != 1 then
        return _invalid_nfa
      let start_state : Nat := frag_s[0]!
      let mut end_state : Nat := frag_e[0]!
      num_states := num_states + 1
      let match_state : Nat := num_states
      for v in (_state_entry OP_MATCH 0 0 0 0) do
        states := states ++ [v]
      states := states.set (((end_state - 1) * 5) + 3) match_state
      let mut out_nfa : List Nat := [1, num_states, start_state, (cset).length]
      for si in (List.range (states).length) do
        out_nfa := out_nfa ++ [states[si]!]
      for ci in (List.range (cset).length) do
        out_nfa := out_nfa ++ [cset[ci]!]
      return out_nfa)

def compile_nfa (pattern : List Nat) : List Nat :=
  Id.run
    (do
      let n : Nat := (pattern).length
      if h1 : n == 0 then
        return [1, 2, 1, 0, OP_JMP, 0, 0, 2, 0, OP_MATCH, 0, 0, 0, 0]
      let mut toks : List Nat := []
      let mut tlen : Nat := 0
      let mut cset : List Nat := []
      let mut group_starts : List Nat := []
      let mut gsp : Nat := 0
      let mut i : Nat := 0
      let mut prev_is_atom : Bool := false
      let mut last_is_quant : Bool := false
      let mut last_is_anchor : Bool := false
      let mut last_atom_start : Nat := 0
      let mut last_atom_end : Nat := 0
      while i < n do
        let c : Nat := pattern[i]!
        let ck : Nat := (_lex_char_kind c)
        if h2 : ck == 1 then
          if h3 : (i + 1) ≥ n then
            return _invalid_nfa
          let nxt : Nat := pattern[(i + 1)]!
          if h4 : prev_is_atom then
            for v in (_tok_triple TOK_CONCAT 0 0) do
              if h5 : tlen < (toks).length then
                toks := toks.set tlen v
              else
                toks := toks ++ [v]
              tlen := tlen + 1
          last_atom_start := tlen
          let sk : Nat := (_shorthand_tag nxt)
          let lit_tag : Nat := (if sk == 0 then TOK_LIT else sk)
          let lit_arg : Nat := (if sk == 0 then (_escape_char_code nxt) else 0)
          for v in (_tok_triple lit_tag lit_arg 0) do
            if h6 : tlen < (toks).length then
              toks := toks.set tlen v
            else
              toks := toks ++ [v]
            tlen := tlen + 1
          last_atom_end := tlen
          prev_is_atom := true
          last_is_quant := false
          last_is_anchor := false
          i := i + 2
          continue
        if h7 : ck == 2 then
          let parsed : List Nat := (_parse_char_class pattern i)
          if h8 : parsed[0]! == 0 then
            return _invalid_nfa
          let next_i : Nat := parsed[1]!
          let neg : Nat := parsed[2]!
          let add_len : Nat := parsed[3]!
          let c_off : Nat := (cset).length
          for k in (List.range add_len) do
            cset := cset ++ [parsed[(4 + k)]!]
          if h9 : prev_is_atom then
            for v in (_tok_triple TOK_CONCAT 0 0) do
              if h10 : tlen < (toks).length then
                toks := toks.set tlen v
              else
                toks := toks ++ [v]
              tlen := tlen + 1
          last_atom_start := tlen
          let cls_tag : Nat := (if neg == 1 then TOK_NCHARSET else TOK_CHARSET)
          for v in (_tok_triple cls_tag c_off add_len) do
            if h11 : tlen < (toks).length then
              toks := toks.set tlen v
            else
              toks := toks ++ [v]
            tlen := tlen + 1
          last_atom_end := tlen
          prev_is_atom := true
          last_is_quant := false
          last_is_anchor := false
          i := next_i
          continue
        if h12 : ck == 3 then
          if h13 : prev_is_atom then
            for v in (_tok_triple TOK_CONCAT 0 0) do
              if h14 : tlen < (toks).length then
                toks := toks.set tlen v
              else
                toks := toks ++ [v]
              tlen := tlen + 1
          if h15 : gsp < (group_starts).length then
            group_starts := group_starts.set gsp tlen
          else
            group_starts := group_starts ++ [tlen]
          gsp := gsp + 1
          for v in (_tok_triple TOK_LPAREN 0 0) do
            if h16 : tlen < (toks).length then
              toks := toks.set tlen v
            else
              toks := toks ++ [v]
            tlen := tlen + 1
          prev_is_atom := false
          last_is_quant := false
          last_is_anchor := false
          i := i + 1
          if h17 : ((i + 1) < n && pattern[i]! == 63 && pattern[(i + 1)]! == 58) then
            i := i + 2
          continue
        if h18 : ck == 4 then
          if h19 : gsp == 0 then
            return _invalid_nfa
          if h20 : !(prev_is_atom) then
            for v in (_tok_triple TOK_EPS 0 0) do
              if h21 : tlen < (toks).length then
                toks := toks.set tlen v
              else
                toks := toks ++ [v]
              tlen := tlen + 1
          gsp := gsp - 1
          let gs : Nat := group_starts[gsp]!
          for v in (_tok_triple TOK_RPAREN 0 0) do
            if h22 : tlen < (toks).length then
              toks := toks.set tlen v
            else
              toks := toks ++ [v]
            tlen := tlen + 1
          last_atom_start := gs
          last_atom_end := tlen
          prev_is_atom := true
          last_is_quant := false
          last_is_anchor := false
          i := i + 1
          continue
        if h23 : ck == 5 then
          if h24 : !(prev_is_atom) then
            for v in (_tok_triple TOK_EPS 0 0) do
              if h25 : tlen < (toks).length then
                toks := toks.set tlen v
              else
                toks := toks ++ [v]
              tlen := tlen + 1
          for v in (_tok_triple TOK_ALT 0 0) do
            if h26 : tlen < (toks).length then
              toks := toks.set tlen v
            else
              toks := toks ++ [v]
            tlen := tlen + 1
          prev_is_atom := false
          last_is_quant := false
          last_is_anchor := false
          i := i + 1
          continue
        if h27 : ck == 6 then
          if h28 : !(prev_is_atom) then
            return _invalid_nfa
          if h29 : last_is_anchor then
            return _invalid_nfa
          if h30 : last_is_quant then
            if h31 : c == 63 then
              i := i + 1
              continue
            return _invalid_nfa
          let q_tag : Nat :=
            (if c == 42 then TOK_STAR else (if c == 43 then TOK_PLUS else (if c == 63 then TOK_QMARK else 0)))
          if h32 : q_tag != 0 then
            for v in (_tok_triple q_tag 0 0) do
              if h33 : tlen < (toks).length then
                toks := toks.set tlen v
              else
                toks := toks ++ [v]
              tlen := tlen + 1
            i := i + 1
          else
            let br : List Nat := (_parse_brace_quant pattern i)
            if h34 : br[0]! == 0 then
              return _invalid_nfa
            if h35 : tlen > (MAX_STATES * 3) then
              return _invalid_nfa
            let rep : List Nat := (_build_repeat_slice toks last_atom_start last_atom_end br[2]! br[3]! br[4]!)
            tlen := last_atom_start
            for ri in (List.range (rep).length) do
              if h36 : tlen < (toks).length then
                toks := toks.set tlen rep[ri]!
              else
                toks := toks ++ [rep[ri]!]
              tlen := tlen + 1
            last_atom_end := tlen
            i := br[1]!
          prev_is_atom := true
          last_is_quant := true
          last_is_anchor := false
          continue
        if h37 : prev_is_atom then
          for v in (_tok_triple TOK_CONCAT 0 0) do
            if h38 : tlen < (toks).length then
              toks := toks.set tlen v
            else
              toks := toks ++ [v]
            tlen := tlen + 1
        last_atom_start := tlen
        let a_tag : Nat :=
          (if c == 46 then TOK_ANY
          else (if c == 94 then TOK_ANCHOR_START else (if c == 36 then TOK_ANCHOR_END else TOK_LIT)))
        let a_arg : Nat := (if c == 46 then 0 else (if c == 94 then 0 else (if c == 36 then 0 else c)))
        if h39 : c == 94 then
          last_is_anchor := true
        else
          if h40 : c == 36 then
            last_is_anchor := true
          else
            last_is_anchor := false
        for v in (_tok_triple a_tag a_arg 0) do
          if h41 : tlen < (toks).length then
            toks := toks.set tlen v
          else
            toks := toks ++ [v]
          tlen := tlen + 1
        last_atom_end := tlen
        prev_is_atom := true
        last_is_quant := false
        i := i + 1
      if h42 : gsp != 0 then
        return _invalid_nfa
      if h43 : !(prev_is_atom) then
        for v in (_tok_triple TOK_EPS 0 0) do
          if h44 : tlen < (toks).length then
            toks := toks.set tlen v
          else
            toks := toks ++ [v]
          tlen := tlen + 1
      let post : List Nat := (_shunting_yard toks tlen)
      if h45 : (post).length == 0 then
        return _invalid_nfa
      return (_build_nfa post cset))

def _nfa_sim (nfa : List Nat) (text : List Nat) (start_pos : Nat) (require_end : Bool) : Nat :=
  Id.run
    (do
      if h1 : !((is_valid_nfa nfa)) then
        return 0
      let num_states : Nat := nfa[1]!
      let start_state : Nat := nfa[2]!
      if h2 : num_states == 0 then
        return 0
      if h3 : (start_state == 0 || start_state > num_states) then
        return 0
      let tlen : Nat := (text).length
      if h4 : start_pos > tlen then
        return 0
      let cbase : Nat := (4 + (num_states * 5))
      let mut vis : List Nat := ((List.range num_states)).map (fun _vi => 0)
      let mut gen : Nat := 1
      let mut cur : List Nat := []
      let mut work : List Nat := [start_state]
      let mut best : Nat := 0
      let mut pos : Nat := start_pos
      while true do
        let mut wi : Nat := 0
        while wi < (work).length do
          let mut s : Nat := work[wi]!
          wi := wi + 1
          if h5 : (s == 0 || s > num_states) then
            continue
          if h6 : vis[(s - 1)]! == gen then
            continue
          vis := vis.set (s - 1) gen
          let off : Nat := (4 + ((s - 1) * 5))
          let op : Nat := nfa[off]!
          let eps_act : Nat :=
            (if op == 0 then 1
            else
              (if op == 4 then 2
              else
                (if op == 3 then 3 else (if op == 5 then (if pos == 0 then 2 else 4) else (if op == 6 then 5 else 0)))))
          if h7 : eps_act == 1 then
            if h8 : (!(require_end) || pos == tlen) then
              best := (pos + 1)
            continue
          if h9 : eps_act == 2 then
            let o1 : Nat := nfa[(off + 3)]!
            if h10 : o1 != 0 then
              work := work ++ [o1]
            continue
          if h11 : eps_act == 3 then
            let o1s : Nat := nfa[(off + 3)]!
            let o2s : Nat := nfa[(off + 4)]!
            if h12 : o1s != 0 then
              work := work ++ [o1s]
            if h13 : o2s != 0 then
              work := work ++ [o2s]
            continue
          if h14 : eps_act == 5 then
            if h15 : pos == tlen then
              let o1e : Nat := nfa[(off + 3)]!
              if h16 : o1e != 0 then
                work := work ++ [o1e]
            continue
          if h17 : eps_act == 0 then
            cur := cur ++ [s]
        if h18 : pos ≥ tlen then
          break
        if h19 : (cur).length == 0 then
          break
        let ch : Nat := text[pos]!
        let mut next_work : List Nat := []
        for ci in (List.range (cur).length) do
          let cs : Nat := cur[ci]!
          let coff : Nat := (4 + ((cs - 1) * 5))
          if h20 : (_state_matches_char nfa cbase coff ch) then
            let nxt_s : Nat := nfa[(coff + 3)]!
            if h21 : nxt_s != 0 then
              next_work := next_work ++ [nxt_s]
        cur := []
        work := next_work
        pos := pos + 1
        gen := gen + 1
      return best)

def nfa_match_prefix (nfa : List Nat) (text : List Nat) : Nat :=
  (_nfa_sim nfa text 0 false)

def nfa_match_at (nfa : List Nat) (text : List Nat) (start_pos : Nat) : Nat :=
  (_nfa_sim nfa text start_pos false)

def nfa_match_bool (nfa : List Nat) (text : List Nat) : Bool :=
  (_nfa_sim nfa text 0 false) > 0

def nfa_fullmatch (nfa : List Nat) (text : List Nat) : Bool :=
  (_nfa_sim nfa text 0 true) > 0

def nfa_search_span (nfa : List Nat) (text : List Nat) (from_pos : Nat) : List Nat :=
  Id.run
    (do
      if h1 : !((is_valid_nfa nfa)) then
        return []
      let tlen : Nat := (text).length
      for pos in (List.range' from_pos ((tlen + 1) - from_pos)) do
        let res : Nat := (_nfa_sim nfa text pos false)
        if h2 : res > 0 then
          return [pos, (res - 1)]
      return [])

def nfa_findall_spans (nfa : List Nat) (text : List Nat) : List Nat :=
  Id.run
    (do
      let mut out : List Nat := []
      if h1 : !((is_valid_nfa nfa)) then
        return out
      let tlen : Nat := (text).length
      let mut pos : Nat := 0
      while pos ≤ tlen do
        let sp : List Nat := (nfa_search_span nfa text pos)
        if h2 : (sp).length != 2 then
          break
        let ms : Nat := sp[0]!
        let me : Nat := sp[1]!
        out := out ++ [ms]
        out := out ++ [me]
        if h3 : me == ms then
          if h4 : ms ≥ tlen then
            break
          pos := (ms + 1)
        else
          pos := me
      return out)

def check_lit_and_prefix : Bool :=
  Id.run
    (do
      let nfa : List Nat := (compile_nfa [97, 98, 99])
      if h1 : !((is_valid_nfa nfa)) then
        return false
      if h2 : (nfa_match_prefix nfa [97, 98, 99, 100]) != 4 then
        return false
      if h3 : (nfa_fullmatch nfa [97, 98, 99, 100]) then
        return false
      if h4 : !((nfa_fullmatch nfa [97, 98, 99])) then
        return false
      if h5 : (nfa_match_prefix nfa [97, 98]) != 0 then
        return false
      return true)

def check_wildcard_and_anchors : Bool :=
  Id.run
    (do
      let nfa : List Nat := (compile_nfa [94, 97, 46, 99, 36])
      if h1 : !((nfa_match_bool nfa [97, 120, 99])) then
        return false
      if h2 : (nfa_match_bool nfa [97, 10, 99]) then
        return false
      if h3 : (nfa_match_bool nfa [97, 120, 99, 100]) then
        return false
      if h4 : (nfa_match_bool nfa [120, 97, 120, 99]) then
        return false
      return true)

def check_quantifiers : Bool :=
  Id.run
    (do
      let nfa_star : List Nat := (compile_nfa [97, 98, 42, 99])
      if h1 : !((nfa_fullmatch nfa_star [97, 99])) then
        return false
      if h2 : !((nfa_fullmatch nfa_star [97, 98, 98, 99])) then
        return false
      let nfa_plus : List Nat := (compile_nfa [97, 98, 43, 99])
      if h3 : (nfa_fullmatch nfa_plus [97, 99]) then
        return false
      if h4 : !((nfa_fullmatch nfa_plus [97, 98, 99])) then
        return false
      let nfa_q : List Nat := (compile_nfa [97, 98, 63, 99])
      if h5 : !((nfa_fullmatch nfa_q [97, 99])) then
        return false
      if h6 : !((nfa_fullmatch nfa_q [97, 98, 99])) then
        return false
      if h7 : (nfa_fullmatch nfa_q [97, 98, 98, 99]) then
        return false
      let nfa_br : List Nat := (compile_nfa [92, 100, 123, 51, 125])
      if h8 : !((nfa_fullmatch nfa_br [49, 50, 51])) then
        return false
      if h9 : (nfa_fullmatch nfa_br [49, 50]) then
        return false
      return true)

def check_classes_and_alt : Bool :=
  Id.run
    (do
      let nfa_cls : List Nat := (compile_nfa [91, 97, 45, 122, 93, 43])
      if h1 : !((nfa_fullmatch nfa_cls [104, 105])) then
        return false
      if h2 : (nfa_fullmatch nfa_cls [49, 50]) then
        return false
      let nfa_alt : List Nat := (compile_nfa [40, 97, 124, 98, 41, 99])
      if h3 : !((nfa_fullmatch nfa_alt [97, 99])) then
        return false
      if h4 : !((nfa_fullmatch nfa_alt [98, 99])) then
        return false
      if h5 : (nfa_fullmatch nfa_alt [99, 99]) then
        return false
      return true)

def check_invalid_patterns : Bool :=
  Id.run
    (do
      if h1 : (is_valid_nfa (compile_nfa [42, 97])) then
        return false
      if h2 : (is_valid_nfa (compile_nfa [97, 91])) then
        return false
      if h3 : (is_valid_nfa (compile_nfa [40, 97])) then
        return false
      if h4 : (is_valid_nfa (compile_nfa [97, 41])) then
        return false
      if h5 : (is_valid_nfa (compile_nfa [97, 123, 51, 44, 50, 125])) then
        return false
      return true)

def check_search_and_zero_len : Bool :=
  Id.run
    (do
      let nfa_d : List Nat := (compile_nfa [92, 100, 43])
      let sp : List Nat := (nfa_search_span nfa_d [97, 49, 50, 98, 51, 52] 0)
      if h1 : (sp).length != 2 then
        return false
      if h2 : (sp[0]! != 1 || sp[1]! != 3) then
        return false
      let fa : List Nat := (nfa_findall_spans nfa_d [97, 49, 50, 98, 51, 52])
      if h3 : (fa).length != 4 then
        return false
      if h4 : (fa[0]! != 1 || fa[1]! != 3 || fa[2]! != 4 || fa[3]! != 6) then
        return false
      let nfa_z : List Nat := (compile_nfa [97, 42])
      let fz : List Nat := (nfa_findall_spans nfa_z [98, 98])
      if h5 : (fz).length != 6 then
        return false
      if h6 : (fz[0]! != 0 || fz[1]! != 0 || fz[4]! != 2 || fz[5]! != 2) then
        return false
      return true)

theorem lemma_char_predicates :
    (((is_digit 48) && (is_digit 57) && !((is_digit 65)) && (is_word_char 95) && (is_word_char 122) &&
          (is_space_char 32) &&
        (is_space_char 10))) =
      true :=
  by native_decide

theorem lemma_lit_and_prefix : (check_lit_and_prefix) = true := by native_decide

theorem lemma_wildcard_and_anchors : (check_wildcard_and_anchors) = true := by native_decide

theorem lemma_quantifiers : (check_quantifiers) = true := by native_decide

theorem lemma_classes_and_alt : (check_classes_and_alt) = true := by native_decide

theorem lemma_invalid_patterns : (check_invalid_patterns) = true := by native_decide

theorem lemma_search_and_zero_len : (check_search_and_zero_len) = true := by native_decide

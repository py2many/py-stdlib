# Verified linear-time Thompson NFA regex compiler & simulator.
#
# Flat NFA layout (List[int], all values >= 0, 0 = NO_STATE, states 1-based):
#   Header (4 ints):
#     nfa[0]: status (1 = valid, 0 = invalid)
#     nfa[1]: num_states
#     nfa[2]: start_state (1-based, 0 if invalid)
#     nfa[3]: cset_len (number of ints in charset table)
#   State s (1 <= s <= num_states) at offset 4 + (s - 1) * 5:
#     [0]: op (0..14)
#     [1]: arg1 (literal code point, or charset start offset)
#     [2]: arg2 (charset int length, must be multiple of 3)
#     [3]: out1 (1-based next state id, 0 = none)
#     [4]: out2 (1-based alternate state id for OP_SPLIT, 0 = none)
#   Charset table at offset cbase = 4 + num_states * 5:
#     Triples (kind, lo, hi):
#       kind 0: char range lo <= ch <= hi
#       kind 1: \d, kind 2: \D
#       kind 3: \w, kind 4: \W
#       kind 5: \s, kind 6: \S

from typing import Annotated, List

from py2many.spec import CHECKER, result
from py2many.theorem import by, lemma

ByteVal = Annotated[int, b -> 0 <= b <= 255]
OpCode = Annotated[int, op -> 0 <= op <= 15]
StateId = Annotated[int, s -> s >= 0]

# NFA opcodes (0..14)
OP_MATCH: int = 0
OP_LIT: int = 1
OP_ANY: int = 2
OP_SPLIT: int = 3
OP_JMP: int = 4
OP_ANCHOR_START: int = 5
OP_ANCHOR_END: int = 6
OP_CLASS_DIGIT: int = 7
OP_CLASS_NDIGIT: int = 8
OP_CLASS_WORD: int = 9
OP_CLASS_NWORD: int = 10
OP_CLASS_SPACE: int = 11
OP_CLASS_NSPACE: int = 12
OP_CHARSET: int = 13
OP_NCHARSET: int = 14

# Internal token tags (used in lexer & shunting-yard)
TOK_LIT: int = 1
TOK_ANY: int = 2
TOK_ANCHOR_START: int = 5
TOK_ANCHOR_END: int = 6
TOK_DIGIT: int = 7
TOK_NDIGIT: int = 8
TOK_WORD: int = 9
TOK_NWORD: int = 10
TOK_SPACE: int = 11
TOK_NSPACE: int = 12
TOK_CHARSET: int = 13
TOK_NCHARSET: int = 14
TOK_EPS: int = 15
TOK_LPAREN: int = 20
TOK_RPAREN: int = 21
TOK_ALT: int = 22
TOK_CONCAT: int = 23
TOK_STAR: int = 24
TOK_PLUS: int = 25
TOK_QMARK: int = 26

MAX_REPEAT: int = 1000
MAX_STATES: int = 16384


def _trunc_list(xs: List[int], new_len: int) -> List[int]:
    out: List[int] = []
    i: int = 0
    limit: int = new_len
    if limit > len(xs):
        limit = len(xs)
    while i < limit:
        out.append(xs[i])
        i = i + 1
    return out


def _invalid_nfa() -> List[int]:
    return [0, 0, 0, 0]


def is_valid_nfa(nfa: List[int]) -> bool:
    if len(nfa) < 4:
        return False
    return nfa[0] == 1


def nfa_state_count(nfa: List[int]) -> int:
    if CHECKER.pre:
        len(nfa) >= 4
    if CHECKER.post:
        result >= 0
    cnt: int = nfa[1]
    return cnt


def is_valid_state_id(s: int, num_states: int) -> bool:
    if CHECKER.pre:
        num_states >= 0
    return s >= 1 and s <= num_states


# ── Character classification predicates ──────────────────────────


def is_digit(ch: int) -> bool:
    return ch >= 48 and ch <= 57


def is_ascii_upper(ch: int) -> bool:
    return ch >= 65 and ch <= 90


def is_ascii_lower(ch: int) -> bool:
    return ch >= 97 and ch <= 122


def is_word_char(ch: int) -> bool:
    if is_digit(ch):
        return True
    if is_ascii_upper(ch):
        return True
    if is_ascii_lower(ch):
        return True
    return ch == 95


def is_space_char(ch: int) -> bool:
    if ch == 32:
        return True
    if ch == 9:
        return True
    if ch == 10:
        return True
    if ch == 13:
        return True
    if ch == 11:
        return True
    return ch == 12


def is_valid_opcode(op: int) -> bool:
    if CHECKER.post:
        result == (op <= 14)
    return op <= 14


def _escape_char_code(ch: int) -> int:
    if ch == 110:
        return 10
    if ch == 114:
        return 13
    if ch == 116:
        return 9
    if ch == 102:
        return 12
    if ch == 118:
        return 11
    if ch == 48:
        return 0
    return ch


def _shorthand_tag(ch: int) -> int:
    if ch == 100:
        return TOK_DIGIT
    if ch == 68:
        return TOK_NDIGIT
    if ch == 119:
        return TOK_WORD
    if ch == 87:
        return TOK_NWORD
    if ch == 115:
        return TOK_SPACE
    if ch == 83:
        return TOK_NSPACE
    return 0


def _shorthand_cset_kind(ch: int) -> int:
    if ch == 100:
        return 1
    if ch == 68:
        return 2
    if ch == 119:
        return 3
    if ch == 87:
        return 4
    if ch == 115:
        return 5
    if ch == 83:
        return 6
    return 0


def _is_quantifier_start(ch: int) -> bool:
    if ch == 42:
        return True
    if ch == 43:
        return True
    if ch == 63:
        return True
    return ch == 123


def _is_atom_tag(tag: int) -> bool:
    return tag >= 1 and tag <= 15


def _tok_prec(tag: int) -> int:
    if tag == TOK_ALT:
        return 1
    if tag == TOK_CONCAT:
        return 2
    return 0


def _match_cset_item(kind: int, lo: int, hi: int, ch: int) -> bool:
    if kind == 0:
        return ch >= lo and ch <= hi
    if kind == 1:
        return is_digit(ch)
    if kind == 2:
        return not is_digit(ch)
    if kind == 3:
        return is_word_char(ch)
    if kind == 4:
        return not is_word_char(ch)
    if kind == 5:
        return is_space_char(ch)
    if kind == 6:
        return not is_space_char(ch)
    return False


def _match_charset(nfa: List[int], cbase: int, start_off: int, byte_len: int, ch: int) -> bool:
    k: int = 0
    while k + 2 < byte_len:
        idx: int = cbase + start_off + k
        kind: int = nfa[idx]
        lo: int = nfa[idx + 1]
        hi: int = nfa[idx + 2]
        if _match_cset_item(kind, lo, hi, ch):
            return True
        k = k + 3
    return False


def _state_matches_char(nfa: List[int], cbase: int, off: int, ch: int) -> bool:
    op: int = nfa[off]
    if op == OP_LIT:
        return ch == nfa[off + 1]
    if op == OP_ANY:
        return ch != 10
    if op == OP_CLASS_DIGIT:
        return is_digit(ch)
    if op == OP_CLASS_NDIGIT:
        return not is_digit(ch)
    if op == OP_CLASS_WORD:
        return is_word_char(ch)
    if op == OP_CLASS_NWORD:
        return not is_word_char(ch)
    if op == OP_CLASS_SPACE:
        return is_space_char(ch)
    if op == OP_CLASS_NSPACE:
        return not is_space_char(ch)
    if op == OP_CHARSET:
        return _match_charset(nfa, cbase, nfa[off + 1], nfa[off + 2], ch)
    if op == OP_NCHARSET:
        return not _match_charset(nfa, cbase, nfa[off + 1], nfa[off + 2], ch)
    return False


# ── Phase 1 helpers: char class & brace quantifier parsing ───────


def _parse_class_hi(pattern: List[int], i: int, lo: int) -> List[int]:
    # Called when pattern[i] == '-' and pattern[i + 1] != ']'.
    # Returns [ok, advance, kind, lo, hi]
    n: int = len(pattern)
    hi_c: int = pattern[i + 1]
    if hi_c == 92:
        if i + 2 >= n:
            return [0, 0, 0, 0, 0]
        if _shorthand_cset_kind(pattern[i + 2]) != 0:
            return [1, 0, 0, lo, lo]
        hi_esc: int = _escape_char_code(pattern[i + 2])
        if hi_esc < lo:
            return [0, 0, 0, 0, 0]
        return [1, 3, 0, lo, hi_esc]
    if hi_c < lo:
        return [0, 0, 0, 0, 0]
    return [1, 2, 0, lo, hi_c]


def _parse_char_class(pattern: List[int], start_i: int) -> List[int]:
    # Returns [ok, next_i, negated, added_len, ...added_triples]
    n: int = len(pattern)
    i: int = start_i + 1
    negated: int = 0
    added: List[int] = []
    if i < n and pattern[i] == 94:
        negated = 1
        i += 1
    if i >= n:
        return [0, i, 0, 0]
    first: bool = True
    closed: bool = False
    while i < n:
        c: int = pattern[i]
        if c == 93 and not first:
            closed = True
            i += 1
            break
        first = False
        lo: int = c
        if c == 92:
            if i + 1 >= n:
                return [0, i, 0, 0]
            nxt: int = pattern[i + 1]
            sk: int = _shorthand_cset_kind(nxt)
            if sk != 0:
                added.append(sk)
                added.append(0)
                added.append(0)
                i += 2
                continue
            lo = _escape_char_code(nxt)
            i += 2
        else:
            i += 1
        if i + 1 < n and pattern[i] == 45 and pattern[i + 1] != 93:
            hr: List[int] = _parse_class_hi(pattern, i, lo)
            if hr[0] == 0:
                return [0, i, 0, 0]
            added.append(hr[2])
            added.append(hr[3])
            added.append(hr[4])
            i += hr[1]
        else:
            added.append(0)
            added.append(lo)
            added.append(lo)
    if not closed:
        return [0, i, 0, 0]
    res: List[int] = [1, i, negated, len(added)]
    k: int = 0
    while k < len(added):
        res.append(added[k])
        k += 1
    return res


def _parse_brace_quant(pattern: List[int], start_i: int) -> List[int]:
    # Returns [ok, next_i, m, n, unbounded]
    n_pat: int = len(pattern)
    i: int = start_i + 1
    if i >= n_pat:
        return [0, i, 0, 0, 0]
    saw_m: bool = False
    m: int = 0
    while i < n_pat and is_digit(pattern[i]):
        saw_m = True
        d_m: int = pattern[i]
        m = m * 10 + (d_m - 48)
        if m > MAX_REPEAT:
            return [0, i, 0, 0, 0]
        i += 1
    if i >= n_pat:
        return [0, i, 0, 0, 0]
    if pattern[i] == 125:
        if not saw_m:
            return [0, i, 0, 0, 0]
        return [1, i + 1, m, m, 0]
    if pattern[i] != 44:
        return [0, i, 0, 0, 0]
    i += 1
    saw_n: bool = False
    max_n: int = 0
    while i < n_pat and is_digit(pattern[i]):
        saw_n = True
        d_n: int = pattern[i]
        max_n = max_n * 10 + (d_n - 48)
        if max_n > MAX_REPEAT:
            return [0, i, 0, 0, 0]
        i += 1
    if i >= n_pat:
        return [0, i, 0, 0, 0]
    if pattern[i] != 125:
        return [0, i, 0, 0, 0]
    if saw_m and saw_n:
        if max_n < m:
            return [0, i, 0, 0, 0]
        return [1, i + 1, m, max_n, 0]
    if saw_m and not saw_n:
        return [1, i + 1, m, 0, 1]
    if not saw_m and saw_n:
        return [1, i + 1, 0, max_n, 0]
    return [0, i, 0, 0, 0]


def _build_repeat_slice(
    toks: List[int], atom_start: int, atom_end: int, m: int, max_n: int, unbounded: int
) -> List[int]:
    atom: List[int] = []
    k: int = atom_start
    while k < atom_end:
        atom.append(toks[k])
        k += 1
    out: List[int] = []
    out.append(TOK_LPAREN)
    out.append(0)
    out.append(0)
    if m == 0 and unbounded == 0 and max_n == 0:
        out.append(TOK_EPS)
        out.append(0)
        out.append(0)
        out.append(TOK_RPAREN)
        out.append(0)
        out.append(0)
        return out
    wrote: bool = False
    r: int = 0
    while r < m:
        if wrote:
            out.append(TOK_CONCAT)
            out.append(0)
            out.append(0)
        j: int = 0
        while j < len(atom):
            out.append(atom[j])
            j += 1
        wrote = True
        r += 1
    if unbounded == 1:
        if wrote:
            out.append(TOK_CONCAT)
            out.append(0)
            out.append(0)
        j2: int = 0
        while j2 < len(atom):
            out.append(atom[j2])
            j2 += 1
        out.append(TOK_STAR)
        out.append(0)
        out.append(0)
    else:
        opt_count: int = max_n - m
        q: int = 0
        while q < opt_count:
            if wrote:
                out.append(TOK_CONCAT)
                out.append(0)
                out.append(0)
            j3: int = 0
            while j3 < len(atom):
                out.append(atom[j3])
                j3 += 1
            out.append(TOK_QMARK)
            out.append(0)
            out.append(0)
            wrote = True
            q += 1
    out.append(TOK_RPAREN)
    out.append(0)
    out.append(0)
    return out


# ── Phase 2: Shunting-yard (infix tokens -> postfix tokens) ──────


def _shunting_yard(toks: List[int], tlen: int) -> List[int]:
    post: List[int] = []
    op_stack: List[int] = []
    osp: int = 0
    ti: int = 0
    while ti + 2 < tlen:
        tag: int = toks[ti]
        a1: int = toks[ti + 1]
        a2: int = toks[ti + 2]
        ti += 3
        if _is_atom_tag(tag):
            post.append(tag)
            post.append(a1)
            post.append(a2)
            continue
        if tag == TOK_STAR or tag == TOK_PLUS or tag == TOK_QMARK:
            post.append(tag)
            post.append(0)
            post.append(0)
            continue
        if tag == TOK_LPAREN:
            if osp < len(op_stack):
                op_stack[osp] = TOK_LPAREN
            else:
                op_stack.append(TOK_LPAREN)
            osp += 1
            continue
        if tag == TOK_RPAREN:
            while osp > 0:
                osp -= 1
                top: int = op_stack[osp]
                if top == TOK_LPAREN:
                    break
                post.append(top)
                post.append(0)
                post.append(0)
            continue
        if tag == TOK_ALT or tag == TOK_CONCAT:
            p_cur: int = _tok_prec(tag)
            while osp > 0:
                top2: int = op_stack[osp - 1]
                if top2 == TOK_LPAREN:
                    break
                if _tok_prec(top2) >= p_cur:
                    osp -= 1
                    post.append(top2)
                    post.append(0)
                    post.append(0)
                else:
                    break
            if osp < len(op_stack):
                op_stack[osp] = tag
            else:
                op_stack.append(tag)
            osp += 1
            continue
    while osp > 0:
        osp -= 1
        top3: int = op_stack[osp]
        if top3 == TOK_LPAREN:
            return []
        post.append(top3)
        post.append(0)
        post.append(0)
    return post


# ── Phase 3: Postfix -> Thompson NFA ─────────────────────────────


def _build_nfa(post: List[int], cset: List[int]) -> List[int]:
    states: List[int] = []
    num_states: int = 0
    frag_s: List[int] = []
    frag_e: List[int] = []
    fsp: int = 0
    pi: int = 0
    plen: int = len(post)
    while pi + 2 < plen:
        ptag: int = post[pi]
        pa1: int = post[pi + 1]
        pa2: int = post[pi + 2]
        pi += 3
        if num_states + 4 > MAX_STATES:
            return _invalid_nfa()
        if _is_atom_tag(ptag):
            op_emit: int = ptag
            if ptag == TOK_EPS:
                op_emit = OP_JMP
            num_states += 1
            sid: int = num_states
            states.append(op_emit)
            states.append(pa1)
            states.append(pa2)
            states.append(0)
            states.append(0)
            if fsp < len(frag_s):
                frag_s[fsp] = sid
                frag_e[fsp] = sid
            else:
                frag_s.append(sid)
                frag_e.append(sid)
            fsp += 1
            continue
        if ptag == TOK_CONCAT:
            if fsp < 2:
                return _invalid_nfa()
            s2: int = frag_s[fsp - 1]
            e2: int = frag_e[fsp - 1]
            s1: int = frag_s[fsp - 2]
            e1: int = frag_e[fsp - 2]
            fsp -= 2
            states[(e1 - 1) * 5 + 3] = s2
            frag_s[fsp] = s1
            frag_e[fsp] = e2
            fsp += 1
            continue
        if ptag == TOK_ALT:
            if fsp < 2:
                return _invalid_nfa()
            s2a: int = frag_s[fsp - 1]
            e2a: int = frag_e[fsp - 1]
            s1a: int = frag_s[fsp - 2]
            e1a: int = frag_e[fsp - 2]
            fsp -= 2
            sp: int = num_states + 1
            jn: int = num_states + 2
            num_states += 2
            states.append(OP_SPLIT)
            states.append(0)
            states.append(0)
            states.append(s1a)
            states.append(s2a)
            states.append(OP_JMP)
            states.append(0)
            states.append(0)
            states.append(0)
            states.append(0)
            states[(e1a - 1) * 5 + 3] = jn
            states[(e2a - 1) * 5 + 3] = jn
            frag_s[fsp] = sp
            frag_e[fsp] = jn
            fsp += 1
            continue
        if fsp < 1:
            return _invalid_nfa()
        s1u: int = frag_s[fsp - 1]
        e1u: int = frag_e[fsp - 1]
        fsp -= 1
        sp_u: int = num_states + 1
        jn_u: int = num_states + 2
        num_states += 2
        states.append(OP_SPLIT)
        states.append(0)
        states.append(0)
        states.append(s1u)
        states.append(jn_u)
        states.append(OP_JMP)
        states.append(0)
        states.append(0)
        states.append(0)
        states.append(0)
        if ptag == TOK_STAR:
            states[(e1u - 1) * 5 + 3] = sp_u
            frag_s[fsp] = sp_u
            frag_e[fsp] = jn_u
            fsp += 1
        elif ptag == TOK_PLUS:
            states[(e1u - 1) * 5 + 3] = sp_u
            frag_s[fsp] = s1u
            frag_e[fsp] = jn_u
            fsp += 1
        elif ptag == TOK_QMARK:
            states[(e1u - 1) * 5 + 3] = jn_u
            frag_s[fsp] = sp_u
            frag_e[fsp] = jn_u
            fsp += 1
        else:
            return _invalid_nfa()
    if fsp != 1:
        return _invalid_nfa()
    start_state: int = frag_s[0]
    end_state: int = frag_e[0]
    num_states += 1
    match_state: int = num_states
    states.append(OP_MATCH)
    states.append(0)
    states.append(0)
    states.append(0)
    states.append(0)
    states[(end_state - 1) * 5 + 3] = match_state

    out_nfa: List[int] = [1, num_states, start_state, len(cset)]
    si: int = 0
    while si < len(states):
        out_nfa.append(states[si])
        si += 1
    ci: int = 0
    while ci < len(cset):
        out_nfa.append(cset[ci])
        ci += 1
    return out_nfa


# ── Main Compiler ────────────────────────────────────────────────


def compile_nfa(pattern: List[int]) -> List[int]:
    n: int = len(pattern)
    if n == 0:
        return [1, 2, 1, 0, OP_JMP, 0, 0, 2, 0, OP_MATCH, 0, 0, 0, 0]

    toks: List[int] = []
    tlen: int = 0
    cset: List[int] = []
    group_starts: List[int] = []
    gsp: int = 0
    i: int = 0
    prev_is_atom: bool = False
    last_is_quant: bool = False
    last_is_anchor: bool = False
    last_atom_start: int = 0
    last_atom_end: int = 0

    while i < n:
        c: int = pattern[i]
        if c == 92:
            if i + 1 >= n:
                return _invalid_nfa()
            nxt: int = pattern[i + 1]
            if prev_is_atom:
                if tlen + 2 < len(toks):
                    toks[tlen] = TOK_CONCAT
                    toks[tlen + 1] = 0
                    toks[tlen + 2] = 0
                else:
                    toks.append(TOK_CONCAT)
                    toks.append(0)
                    toks.append(0)
                tlen += 3
            last_atom_start = tlen
            sk: int = _shorthand_tag(nxt)
            lit_tag: int = sk
            lit_arg: int = 0
            if sk == 0:
                lit_tag = TOK_LIT
                lit_arg = _escape_char_code(nxt)
            if tlen + 2 < len(toks):
                toks[tlen] = lit_tag
                toks[tlen + 1] = lit_arg
                toks[tlen + 2] = 0
            else:
                toks.append(lit_tag)
                toks.append(lit_arg)
                toks.append(0)
            tlen += 3
            last_atom_end = tlen
            prev_is_atom = True
            last_is_quant = False
            last_is_anchor = False
            i += 2
            continue
        if c == 91:
            parsed: List[int] = _parse_char_class(pattern, i)
            if parsed[0] == 0:
                return _invalid_nfa()
            next_i: int = parsed[1]
            neg: int = parsed[2]
            add_len: int = parsed[3]
            c_off: int = len(cset)
            k: int = 0
            while k < add_len:
                cset.append(parsed[4 + k])
                k += 1
            if prev_is_atom:
                if tlen + 2 < len(toks):
                    toks[tlen] = TOK_CONCAT
                    toks[tlen + 1] = 0
                    toks[tlen + 2] = 0
                else:
                    toks.append(TOK_CONCAT)
                    toks.append(0)
                    toks.append(0)
                tlen += 3
            last_atom_start = tlen
            cls_tag: int = TOK_CHARSET
            if neg == 1:
                cls_tag = TOK_NCHARSET
            if tlen + 2 < len(toks):
                toks[tlen] = cls_tag
                toks[tlen + 1] = c_off
                toks[tlen + 2] = add_len
            else:
                toks.append(cls_tag)
                toks.append(c_off)
                toks.append(add_len)
            tlen += 3
            last_atom_end = tlen
            prev_is_atom = True
            last_is_quant = False
            last_is_anchor = False
            i = next_i
            continue
        if c == 40:
            if prev_is_atom:
                if tlen + 2 < len(toks):
                    toks[tlen] = TOK_CONCAT
                    toks[tlen + 1] = 0
                    toks[tlen + 2] = 0
                else:
                    toks.append(TOK_CONCAT)
                    toks.append(0)
                    toks.append(0)
                tlen += 3
            if gsp < len(group_starts):
                group_starts[gsp] = tlen
            else:
                group_starts.append(tlen)
            gsp += 1
            if tlen + 2 < len(toks):
                toks[tlen] = TOK_LPAREN
                toks[tlen + 1] = 0
                toks[tlen + 2] = 0
            else:
                toks.append(TOK_LPAREN)
                toks.append(0)
                toks.append(0)
            tlen += 3
            prev_is_atom = False
            last_is_quant = False
            last_is_anchor = False
            i += 1
            if i + 1 < n and pattern[i] == 63 and pattern[i + 1] == 58:
                i += 2
            continue
        if c == 41:
            if gsp == 0:
                return _invalid_nfa()
            if not prev_is_atom:
                if tlen + 2 < len(toks):
                    toks[tlen] = TOK_EPS
                    toks[tlen + 1] = 0
                    toks[tlen + 2] = 0
                else:
                    toks.append(TOK_EPS)
                    toks.append(0)
                    toks.append(0)
                tlen += 3
            gsp -= 1
            gs: int = group_starts[gsp]
            if tlen + 2 < len(toks):
                toks[tlen] = TOK_RPAREN
                toks[tlen + 1] = 0
                toks[tlen + 2] = 0
            else:
                toks.append(TOK_RPAREN)
                toks.append(0)
                toks.append(0)
            tlen += 3
            last_atom_start = gs
            last_atom_end = tlen
            prev_is_atom = True
            last_is_quant = False
            last_is_anchor = False
            i += 1
            continue
        if c == 124:
            if not prev_is_atom:
                if tlen + 2 < len(toks):
                    toks[tlen] = TOK_EPS
                    toks[tlen + 1] = 0
                    toks[tlen + 2] = 0
                else:
                    toks.append(TOK_EPS)
                    toks.append(0)
                    toks.append(0)
                tlen += 3
            if tlen + 2 < len(toks):
                toks[tlen] = TOK_ALT
                toks[tlen + 1] = 0
                toks[tlen + 2] = 0
            else:
                toks.append(TOK_ALT)
                toks.append(0)
                toks.append(0)
            tlen += 3
            prev_is_atom = False
            last_is_quant = False
            last_is_anchor = False
            i += 1
            continue
        if _is_quantifier_start(c):
            if not prev_is_atom:
                return _invalid_nfa()
            if last_is_anchor:
                return _invalid_nfa()
            if last_is_quant:
                if c == 63:
                    i += 1
                    continue
                return _invalid_nfa()
            if c == 42 or c == 43 or c == 63:
                q_tag: int = TOK_STAR
                if c == 43:
                    q_tag = TOK_PLUS
                elif c == 63:
                    q_tag = TOK_QMARK
                if tlen + 2 < len(toks):
                    toks[tlen] = q_tag
                    toks[tlen + 1] = 0
                    toks[tlen + 2] = 0
                else:
                    toks.append(q_tag)
                    toks.append(0)
                    toks.append(0)
                tlen += 3
                i += 1
            else:
                br: List[int] = _parse_brace_quant(pattern, i)
                if br[0] == 0:
                    return _invalid_nfa()
                if tlen > MAX_STATES * 3:
                    return _invalid_nfa()
                rep: List[int] = _build_repeat_slice(
                    toks, last_atom_start, last_atom_end, br[2], br[3], br[4]
                )
                tlen = last_atom_start
                ri: int = 0
                while ri < len(rep):
                    if tlen < len(toks):
                        toks[tlen] = rep[ri]
                    else:
                        toks.append(rep[ri])
                    tlen += 1
                    ri += 1
                last_atom_end = tlen
                i = br[1]
            prev_is_atom = True
            last_is_quant = True
            last_is_anchor = False
            continue
        if prev_is_atom:
            if tlen + 2 < len(toks):
                toks[tlen] = TOK_CONCAT
                toks[tlen + 1] = 0
                toks[tlen + 2] = 0
            else:
                toks.append(TOK_CONCAT)
                toks.append(0)
                toks.append(0)
            tlen += 3
        last_atom_start = tlen
        a_tag: int = TOK_LIT
        a_arg: int = c
        if c == 46:
            a_tag = TOK_ANY
            a_arg = 0
            last_is_anchor = False
        elif c == 94:
            a_tag = TOK_ANCHOR_START
            a_arg = 0
            last_is_anchor = True
        elif c == 36:
            a_tag = TOK_ANCHOR_END
            a_arg = 0
            last_is_anchor = True
        else:
            last_is_anchor = False
        if tlen + 2 < len(toks):
            toks[tlen] = a_tag
            toks[tlen + 1] = a_arg
            toks[tlen + 2] = 0
        else:
            toks.append(a_tag)
            toks.append(a_arg)
            toks.append(0)
        tlen += 3
        last_atom_end = tlen
        prev_is_atom = True
        last_is_quant = False
        i += 1

    if gsp != 0:
        return _invalid_nfa()
    if not prev_is_atom:
        if tlen + 2 < len(toks):
            toks[tlen] = TOK_EPS
            toks[tlen + 1] = 0
            toks[tlen + 2] = 0
        else:
            toks.append(TOK_EPS)
            toks.append(0)
            toks.append(0)
        tlen += 3

    post: List[int] = _shunting_yard(toks, tlen)
    if len(post) == 0:
        return _invalid_nfa()
    return _build_nfa(post, cset)


# ── Linear-time Thompson NFA Simulator ───────────────────────────


def _nfa_sim(
    nfa: List[int], text: List[int], start_pos: int, require_end: bool
) -> int:
    # Returns 0 if no match, or (end_pos + 1) for greedy leftmost-longest match.
    if not is_valid_nfa(nfa):
        return 0
    num_states: int = nfa[1]
    start_state: int = nfa[2]
    if num_states == 0:
        return 0
    if start_state == 0 or start_state > num_states:
        return 0
    tlen: int = len(text)
    if start_pos > tlen:
        return 0
    cbase: int = 4 + num_states * 5

    vis: List[int] = []
    vi: int = 0
    while vi < num_states:
        vis.append(0)
        vi += 1

    gen: int = 1
    cur: List[int] = []
    work: List[int] = [start_state]
    best: int = 0
    pos: int = start_pos

    while True:
        wi: int = 0
        while wi < len(work):
            s: int = work[wi]
            wi += 1
            if s == 0 or s > num_states:
                continue
            if vis[s - 1] == gen:
                continue
            vis[s - 1] = gen
            off: int = 4 + (s - 1) * 5
            op: int = nfa[off]
            if op == OP_MATCH:
                if not require_end or pos == tlen:
                    best = pos + 1
            elif op == OP_JMP:
                o1: int = nfa[off + 3]
                if o1 != 0:
                    work.append(o1)
            elif op == OP_SPLIT:
                o1s: int = nfa[off + 3]
                o2s: int = nfa[off + 4]
                if o1s != 0:
                    work.append(o1s)
                if o2s != 0:
                    work.append(o2s)
            elif op == OP_ANCHOR_START:
                if pos == 0:
                    o1a: int = nfa[off + 3]
                    if o1a != 0:
                        work.append(o1a)
            elif op == OP_ANCHOR_END:
                if pos == tlen:
                    o1e: int = nfa[off + 3]
                    if o1e != 0:
                        work.append(o1e)
            else:
                cur.append(s)
        if pos >= tlen:
            break
        if len(cur) == 0:
            break
        ch: int = text[pos]
        next_work: List[int] = []
        ci: int = 0
        while ci < len(cur):
            cs: int = cur[ci]
            coff: int = 4 + (cs - 1) * 5
            if _state_matches_char(nfa, cbase, coff, ch):
                nxt_s: int = nfa[coff + 3]
                if nxt_s != 0:
                    next_work.append(nxt_s)
            ci += 1
        cur = []
        work = next_work
        pos += 1
        gen += 1

    return best


def nfa_match_prefix(nfa: List[int], text: List[int]) -> int:
    # Returns (end_pos + 1) if matched at index 0, or 0 if no match.
    return _nfa_sim(nfa, text, 0, False)


def nfa_match_at(nfa: List[int], text: List[int], start_pos: int) -> int:
    # Returns (end_pos + 1) if matched at start_pos, or 0 if no match.
    return _nfa_sim(nfa, text, start_pos, False)


def nfa_match_bool(nfa: List[int], text: List[int]) -> bool:
    return _nfa_sim(nfa, text, 0, False) > 0


def nfa_fullmatch(nfa: List[int], text: List[int]) -> bool:
    return _nfa_sim(nfa, text, 0, True) > 0


def nfa_search_span(nfa: List[int], text: List[int], from_pos: int) -> List[int]:
    # Returns [start, end] for leftmost-longest match starting >= from_pos, or [] if none.
    if not is_valid_nfa(nfa):
        return []
    tlen: int = len(text)
    pos: int = from_pos
    while pos <= tlen:
        res: int = _nfa_sim(nfa, text, pos, False)
        if res > 0:
            return [pos, res - 1]
        pos += 1
    return []


def nfa_findall_spans(nfa: List[int], text: List[int]) -> List[int]:
    # Returns flat [s0, e0, s1, e1, ...]; advances by 1 after zero-length matches.
    out: List[int] = []
    if not is_valid_nfa(nfa):
        return out
    tlen: int = len(text)
    pos: int = 0
    while pos <= tlen:
        sp: List[int] = nfa_search_span(nfa, text, pos)
        if len(sp) != 2:
            break
        ms: int = sp[0]
        me: int = sp[1]
        out.append(ms)
        out.append(me)
        if me == ms:
            if ms >= tlen:
                break
            pos = ms + 1
        else:
            pos = me
    return out


# ── Verification helpers & Lean 4 lemmas ─────────────────────────


def check_lit_and_prefix() -> bool:
    # pattern "abc" = [97, 98, 99]
    nfa: List[int] = compile_nfa([97, 98, 99])
    if not is_valid_nfa(nfa):
        return False
    if nfa_match_prefix(nfa, [97, 98, 99, 100]) != 4:
        return False
    if nfa_fullmatch(nfa, [97, 98, 99, 100]):
        return False
    if not nfa_fullmatch(nfa, [97, 98, 99]):
        return False
    if nfa_match_prefix(nfa, [97, 98]) != 0:
        return False
    return True


def check_wildcard_and_anchors() -> bool:
    # "^a.c$" = [94, 97, 46, 99, 36]
    nfa: List[int] = compile_nfa([94, 97, 46, 99, 36])
    if not nfa_match_bool(nfa, [97, 120, 99]):
        return False
    if nfa_match_bool(nfa, [97, 10, 99]):
        return False
    if nfa_match_bool(nfa, [97, 120, 99, 100]):
        return False
    if nfa_match_bool(nfa, [120, 97, 120, 99]):
        return False
    return True


def check_quantifiers() -> bool:
    # "ab*c" = [97, 98, 42, 99]
    nfa_star: List[int] = compile_nfa([97, 98, 42, 99])
    if not nfa_fullmatch(nfa_star, [97, 99]):
        return False
    if not nfa_fullmatch(nfa_star, [97, 98, 98, 99]):
        return False
    # "ab+c" = [97, 98, 43, 99]
    nfa_plus: List[int] = compile_nfa([97, 98, 43, 99])
    if nfa_fullmatch(nfa_plus, [97, 99]):
        return False
    if not nfa_fullmatch(nfa_plus, [97, 98, 99]):
        return False
    # "ab?c" = [97, 98, 63, 99]
    nfa_q: List[int] = compile_nfa([97, 98, 63, 99])
    if not nfa_fullmatch(nfa_q, [97, 99]):
        return False
    if not nfa_fullmatch(nfa_q, [97, 98, 99]):
        return False
    if nfa_fullmatch(nfa_q, [97, 98, 98, 99]):
        return False
    # "\d{3}" = [92, 100, 123, 51, 125]
    nfa_br: List[int] = compile_nfa([92, 100, 123, 51, 125])
    if not nfa_fullmatch(nfa_br, [49, 50, 51]):
        return False
    if nfa_fullmatch(nfa_br, [49, 50]):
        return False
    return True


def check_classes_and_alt() -> bool:
    # "[a-z]+" = [91, 97, 45, 122, 93, 43]
    nfa_cls: List[int] = compile_nfa([91, 97, 45, 122, 93, 43])
    if not nfa_fullmatch(nfa_cls, [104, 105]):
        return False
    if nfa_fullmatch(nfa_cls, [49, 50]):
        return False
    # "(a|b)c" = [40, 97, 124, 98, 41, 99]
    nfa_alt: List[int] = compile_nfa([40, 97, 124, 98, 41, 99])
    if not nfa_fullmatch(nfa_alt, [97, 99]):
        return False
    if not nfa_fullmatch(nfa_alt, [98, 99]):
        return False
    if nfa_fullmatch(nfa_alt, [99, 99]):
        return False
    return True


def check_invalid_patterns() -> bool:
    # "*invalid" starts with '*' (42)
    if is_valid_nfa(compile_nfa([42, 97])):
        return False
    # "a[" unclosed '[' (91)
    if is_valid_nfa(compile_nfa([97, 91])):
        return False
    # "(a" unclosed '(' (40)
    if is_valid_nfa(compile_nfa([40, 97])):
        return False
    # "a)" stray ')' (41)
    if is_valid_nfa(compile_nfa([97, 41])):
        return False
    # "a{3,2}" invalid brace range
    if is_valid_nfa(compile_nfa([97, 123, 51, 44, 50, 125])):
        return False
    return True


def check_search_and_zero_len() -> bool:
    # search "\d+" in "a12b34" -> [1, 3]
    nfa_d: List[int] = compile_nfa([92, 100, 43])
    sp: List[int] = nfa_search_span(nfa_d, [97, 49, 50, 98, 51, 52], 0)
    if len(sp) != 2:
        return False
    if sp[0] != 1 or sp[1] != 3:
        return False
    # findall "\d+" in "a12b34" -> [1, 3, 4, 6]
    fa: List[int] = nfa_findall_spans(nfa_d, [97, 49, 50, 98, 51, 52])
    if len(fa) != 4:
        return False
    if fa[0] != 1 or fa[1] != 3 or fa[2] != 4 or fa[3] != 6:
        return False
    # findall "a*" in "bb" -> [0, 0, 1, 1, 2, 2] (no infinite loop!)
    nfa_z: List[int] = compile_nfa([97, 42])
    fz: List[int] = nfa_findall_spans(nfa_z, [98, 98])
    if len(fz) != 6:
        return False
    if fz[0] != 0 or fz[1] != 0 or fz[4] != 2 or fz[5] != 2:
        return False
    return True


@lemma
@by("native_decide")
def lemma_char_predicates() -> bool:
    return (
        is_digit(48)
        and is_digit(57)
        and not is_digit(65)
        and is_word_char(95)
        and is_word_char(122)
        and is_space_char(32)
        and is_space_char(10)
    )


@lemma
@by("native_decide")
def lemma_lit_and_prefix() -> bool:
    return check_lit_and_prefix()


@lemma
@by("native_decide")
def lemma_wildcard_and_anchors() -> bool:
    return check_wildcard_and_anchors()


@lemma
@by("native_decide")
def lemma_quantifiers() -> bool:
    return check_quantifiers()


@lemma
@by("native_decide")
def lemma_classes_and_alt() -> bool:
    return check_classes_and_alt()


@lemma
@by("native_decide")
def lemma_invalid_patterns() -> bool:
    return check_invalid_patterns()


@lemma
@by("native_decide")
def lemma_search_and_zero_len() -> bool:
    return check_search_and_zero_len()

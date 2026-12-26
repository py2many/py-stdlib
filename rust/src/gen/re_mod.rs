#![allow(dead_code)]
#![allow(clippy::assertions_on_constants)]
#![allow(clippy::bool_comparison)]
#![allow(clippy::collapsible_else_if)]
#![allow(clippy::comparison_to_empty)]
#![allow(clippy::double_parens)] // https://github.com/adsharma/py2many/issues/17
#![allow(clippy::eq_op)]
#![allow(clippy::let_with_type_underscore)]
#![allow(clippy::map_identity)]
#![allow(clippy::needless_return)]
#![allow(clippy::nonminimal_bool)]
#![allow(clippy::partialeq_to_none)]
#![allow(clippy::print_literal)]
#![allow(clippy::ptr_arg)]
#![allow(clippy::redundant_static_lifetimes)] // https://github.com/adsharma/py2many/issues/266
#![allow(clippy::unnecessary_cast)]
#![allow(clippy::upper_case_acronyms)]
#![allow(clippy::useless_vec)]
#![allow(non_camel_case_types)]
#![allow(non_snake_case)]
#![allow(non_upper_case_globals)]
#![allow(unused_imports)]
#![allow(unused_mut)]
#![allow(unused_parens)]

use std::collections;

pub type ByteVal = i32;
pub type OpCode = i32;
pub type StateId = i32;
pub const OP_MATCH: i32 = 0;
pub const OP_LIT: i32 = 1;
pub const OP_ANY: i32 = 2;
pub const OP_SPLIT: i32 = 3;
pub const OP_JMP: i32 = 4;
pub const OP_ANCHOR_START: i32 = 5;
pub const OP_ANCHOR_END: i32 = 6;
pub const OP_CLASS_DIGIT: i32 = 7;
pub const OP_CLASS_NDIGIT: i32 = 8;
pub const OP_CLASS_WORD: i32 = 9;
pub const OP_CLASS_NWORD: i32 = 10;
pub const OP_CLASS_SPACE: i32 = 11;
pub const OP_CLASS_NSPACE: i32 = 12;
pub const OP_CHARSET: i32 = 13;
pub const OP_NCHARSET: i32 = 14;
pub const TOK_LIT: i32 = 1;
pub const TOK_ANY: i32 = 2;
pub const TOK_ANCHOR_START: i32 = 5;
pub const TOK_ANCHOR_END: i32 = 6;
pub const TOK_DIGIT: i32 = 7;
pub const TOK_NDIGIT: i32 = 8;
pub const TOK_WORD: i32 = 9;
pub const TOK_NWORD: i32 = 10;
pub const TOK_SPACE: i32 = 11;
pub const TOK_NSPACE: i32 = 12;
pub const TOK_CHARSET: i32 = 13;
pub const TOK_NCHARSET: i32 = 14;
pub const TOK_EPS: i32 = 15;
pub const TOK_LPAREN: i32 = 20;
pub const TOK_RPAREN: i32 = 21;
pub const TOK_ALT: i32 = 22;
pub const TOK_CONCAT: i32 = 23;
pub const TOK_STAR: i32 = 24;
pub const TOK_PLUS: i32 = 25;
pub const TOK_QMARK: i32 = 26;
pub const MAX_REPEAT: i32 = 1000;
pub const MAX_STATES: i32 = 16384;
pub fn _trunc_list(xs: &Vec<i32>, new_len: i32) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    let mut i: i32 = 0;
    let mut limit: i32 = new_len;
    if limit > xs.len() as i32 {
        limit = xs.len() as i32;
    }
    while i < limit {
        out.push(xs[i as usize]);
        i += 1;
    }
    return out;
}

pub fn _invalid_nfa() -> Vec<i32> {
    return vec![0, 0, 0, 0];
}

pub fn is_valid_nfa(nfa: &Vec<i32>) -> bool {
    if (nfa.len() as i32 as i32) < 4 {
        return false;
    }
    return nfa[0 as usize] == 1;
}

pub fn nfa_state_count(nfa: &Vec<i32>) -> i32 {
    let cnt: i32 = nfa[1 as usize];
    return cnt;
}

pub fn is_valid_state_id(s: i32, num_states: i32) -> bool {
    return s >= 1 && s <= num_states;
}

pub fn is_digit(ch: i32) -> bool {
    return ch >= 48 && ch <= 57;
}

pub fn is_ascii_upper(ch: i32) -> bool {
    return ch >= 65 && ch <= 90;
}

pub fn is_ascii_lower(ch: i32) -> bool {
    return ch >= 97 && ch <= 122;
}

pub fn is_word_char(ch: i32) -> bool {
    if is_digit(ch) {
        return true;
    }
    if is_ascii_upper(ch) {
        return true;
    }
    if is_ascii_lower(ch) {
        return true;
    }
    return ch == 95;
}

pub fn is_space_char(ch: i32) -> bool {
    if ch == 32 {
        return true;
    }
    if ch == 9 {
        return true;
    }
    if ch == 10 {
        return true;
    }
    if ch == 13 {
        return true;
    }
    if ch == 11 {
        return true;
    }
    return ch == 12;
}

pub fn is_valid_opcode(op: i32) -> bool {
    return op <= 14;
}

pub fn _escape_char_code(ch: i32) -> i32 {
    if ch == 110 {
        return 10;
    }
    if ch == 114 {
        return 13;
    }
    if ch == 116 {
        return 9;
    }
    if ch == 102 {
        return 12;
    }
    if ch == 118 {
        return 11;
    }
    if ch == 48 {
        return 0;
    }
    return ch;
}

pub fn _shorthand_tag(ch: i32) -> i32 {
    if ch == 100 {
        return TOK_DIGIT;
    }
    if ch == 68 {
        return TOK_NDIGIT;
    }
    if ch == 119 {
        return TOK_WORD;
    }
    if ch == 87 {
        return TOK_NWORD;
    }
    if ch == 115 {
        return TOK_SPACE;
    }
    if ch == 83 {
        return TOK_NSPACE;
    }
    return 0;
}

pub fn _shorthand_cset_kind(ch: i32) -> i32 {
    if ch == 100 {
        return 1;
    }
    if ch == 68 {
        return 2;
    }
    if ch == 119 {
        return 3;
    }
    if ch == 87 {
        return 4;
    }
    if ch == 115 {
        return 5;
    }
    if ch == 83 {
        return 6;
    }
    return 0;
}

pub fn _is_quantifier_start(ch: i32) -> bool {
    if ch == 42 {
        return true;
    }
    if ch == 43 {
        return true;
    }
    if ch == 63 {
        return true;
    }
    return ch == 123;
}

pub fn _is_atom_tag(tag: i32) -> bool {
    return tag >= 1 && tag <= 15;
}

pub fn _tok_prec(tag: i32) -> i32 {
    if tag == TOK_ALT {
        return 1;
    }
    if tag == TOK_CONCAT {
        return 2;
    }
    return 0;
}

pub fn _match_cset_item(kind: i32, lo: i32, hi: i32, ch: i32) -> bool {
    if kind == 0 {
        return ch >= lo && ch <= hi;
    }
    if kind == 1 {
        return is_digit(ch);
    }
    if kind == 2 {
        return !(is_digit(ch));
    }
    if kind == 3 {
        return is_word_char(ch);
    }
    if kind == 4 {
        return !(is_word_char(ch));
    }
    if kind == 5 {
        return is_space_char(ch);
    }
    if kind == 6 {
        return !(is_space_char(ch));
    }
    return false;
}

pub fn _match_charset(nfa: &Vec<i32>, cbase: i32, start_off: i32, byte_len: i32, ch: i32) -> bool {
    let mut k: i32 = 0;
    while (k + 2) < byte_len {
        let idx: i32 = ((cbase + start_off) + k);
        let kind: i32 = nfa[idx as usize];
        let lo: i32 = nfa[(idx + 1) as usize];
        let hi: i32 = nfa[(idx + 2) as usize];
        if _match_cset_item(kind, lo, hi, ch) {
            return true;
        }
        k += 3;
    }
    return false;
}

pub fn _state_matches_char(nfa: &Vec<i32>, cbase: i32, off: i32, ch: i32) -> bool {
    let op: i32 = nfa[off as usize];
    if op == OP_LIT {
        return ch == nfa[(off + 1) as usize];
    }
    if op == OP_ANY {
        return ch != 10;
    }
    if op == OP_CLASS_DIGIT {
        return is_digit(ch);
    }
    if op == OP_CLASS_NDIGIT {
        return !(is_digit(ch));
    }
    if op == OP_CLASS_WORD {
        return is_word_char(ch);
    }
    if op == OP_CLASS_NWORD {
        return !(is_word_char(ch));
    }
    if op == OP_CLASS_SPACE {
        return is_space_char(ch);
    }
    if op == OP_CLASS_NSPACE {
        return !(is_space_char(ch));
    }
    if op == OP_CHARSET {
        return _match_charset(
            nfa,
            cbase,
            nfa[(off + 1) as usize],
            nfa[(off + 2) as usize],
            ch,
        );
    }
    if op == OP_NCHARSET {
        return !(_match_charset(
            nfa,
            cbase,
            nfa[(off + 1) as usize],
            nfa[(off + 2) as usize],
            ch,
        ));
    }
    return false;
}

pub fn _parse_class_hi(pattern: &Vec<i32>, i: i32, lo: i32) -> Vec<i32> {
    let n: i32 = pattern.len() as i32;
    let hi_c: i32 = pattern[(i + 1) as usize];
    if hi_c == 92 {
        if (i + 2) >= n {
            return vec![0, 0, 0, 0, 0];
        }
        if _shorthand_cset_kind(pattern[(i + 2) as usize]) != 0 {
            return vec![1, 0, 0, lo, lo];
        }
        let hi_esc: i32 = _escape_char_code(pattern[(i + 2) as usize]);
        if hi_esc < lo {
            return vec![0, 0, 0, 0, 0];
        }
        return vec![1, 3, 0, lo, hi_esc];
    }
    if hi_c < lo {
        return vec![0, 0, 0, 0, 0];
    }
    return vec![1, 2, 0, lo, hi_c];
}

pub fn _parse_char_class(pattern: &Vec<i32>, start_i: i32) -> Vec<i32> {
    let n: i32 = pattern.len() as i32;
    let mut i: i32 = (start_i + 1);
    let mut negated: i32 = 0;
    let mut added: Vec<i32> = vec![];
    if i < n && pattern[i as usize] == 94 {
        negated = 1;
        i += 1;
    }
    if i >= n {
        return vec![0, i, 0, 0];
    }
    let mut first: bool = true;
    let mut closed: bool = false;
    while i < n {
        let c: i32 = pattern[i as usize];
        if c == 93 && !(first) {
            closed = true;
            i += 1;
            break;
        }
        first = false;
        let mut lo: i32 = c;
        if c == 92 {
            if (i + 1) >= n {
                return vec![0, i, 0, 0];
            }
            let nxt: i32 = pattern[(i + 1) as usize];
            let sk: i32 = _shorthand_cset_kind(nxt);
            if sk != 0 {
                added.push(sk);
                added.push(0);
                added.push(0);
                i += 2;
                continue;
            }
            lo = _escape_char_code(nxt);
            i += 2;
        } else {
            i += 1;
        }
        if (i + 1) < n && pattern[i as usize] == 45 && pattern[(i + 1) as usize] != 93 {
            let hr: Vec<i32> = _parse_class_hi(pattern, i, lo);
            if hr[0 as usize] == 0 {
                return vec![0, i, 0, 0];
            }
            added.push(hr[2 as usize]);
            added.push(hr[3 as usize]);
            added.push(hr[4 as usize]);
            i += hr[1 as usize];
        } else {
            added.push(0);
            added.push(lo);
            added.push(lo);
        }
    }
    if !(closed) {
        return vec![0, i, 0, 0];
    }
    let mut res: Vec<i32> = vec![1, i, negated, added.len() as i32];
    let mut k: i32 = 0;
    while k < (added.len() as i32 as i32) {
        res.push(added[k as usize]);
        k += 1;
    }
    return res;
}

pub fn _parse_brace_quant(pattern: &Vec<i32>, start_i: i32) -> Vec<i32> {
    let n_pat: i32 = pattern.len() as i32;
    let mut i: i32 = (start_i + 1);
    if i >= n_pat {
        return vec![0, i, 0, 0, 0];
    }
    let mut saw_m: bool = false;
    let mut m: i32 = 0;
    while i < n_pat && is_digit(pattern[i as usize]) {
        saw_m = true;
        let d_m: i32 = pattern[i as usize];
        m = ((m * 10) + (d_m - 48));
        if m > MAX_REPEAT {
            return vec![0, i, 0, 0, 0];
        }
        i += 1;
    }
    if i >= n_pat {
        return vec![0, i, 0, 0, 0];
    }
    if pattern[i as usize] == 125 {
        if !(saw_m) {
            return vec![0, i, 0, 0, 0];
        }
        return vec![1, (i + 1), m, m, 0];
    }
    if pattern[i as usize] != 44 {
        return vec![0, i, 0, 0, 0];
    }
    i += 1;
    let mut saw_n: bool = false;
    let mut max_n: i32 = 0;
    while i < n_pat && is_digit(pattern[i as usize]) {
        saw_n = true;
        let d_n: i32 = pattern[i as usize];
        max_n = ((max_n * 10) + (d_n - 48));
        if max_n > MAX_REPEAT {
            return vec![0, i, 0, 0, 0];
        }
        i += 1;
    }
    if i >= n_pat {
        return vec![0, i, 0, 0, 0];
    }
    if pattern[i as usize] != 125 {
        return vec![0, i, 0, 0, 0];
    }
    if saw_m && saw_n {
        if max_n < m {
            return vec![0, i, 0, 0, 0];
        }
        return vec![1, (i + 1), m, max_n, 0];
    }
    if saw_m && !(saw_n) {
        return vec![1, (i + 1), m, 0, 1];
    }
    if !(saw_m) && saw_n {
        return vec![1, (i + 1), 0, max_n, 0];
    }
    return vec![0, i, 0, 0, 0];
}

pub fn _build_repeat_slice(
    toks: &Vec<i32>,
    atom_start: i32,
    atom_end: i32,
    m: i32,
    max_n: i32,
    unbounded: i32,
) -> Vec<i32> {
    let mut atom: Vec<i32> = vec![];
    let mut k: i32 = atom_start;
    while k < atom_end {
        atom.push(toks[k as usize]);
        k += 1;
    }
    let mut out: Vec<i32> = vec![];
    out.push(TOK_LPAREN);
    out.push(0);
    out.push(0);
    if m == 0 && unbounded == 0 && max_n == 0 {
        out.push(TOK_EPS);
        out.push(0);
        out.push(0);
        out.push(TOK_RPAREN);
        out.push(0);
        out.push(0);
        return out;
    }
    let mut wrote: bool = false;
    let mut r: i32 = 0;
    while r < m {
        if wrote {
            out.push(TOK_CONCAT);
            out.push(0);
            out.push(0);
        }
        let mut j: i32 = 0;
        while j < (atom.len() as i32 as i32) {
            out.push(atom[j as usize]);
            j += 1;
        }
        wrote = true;
        r += 1;
    }
    if unbounded == 1 {
        if wrote {
            out.push(TOK_CONCAT);
            out.push(0);
            out.push(0);
        }
        let mut j2: i32 = 0;
        while j2 < (atom.len() as i32 as i32) {
            out.push(atom[j2 as usize]);
            j2 += 1;
        }
        out.push(TOK_STAR);
        out.push(0);
        out.push(0);
    } else {
        let opt_count: i32 = (max_n - m);
        let mut q: i32 = 0;
        while q < opt_count {
            if wrote {
                out.push(TOK_CONCAT);
                out.push(0);
                out.push(0);
            }
            let mut j3: i32 = 0;
            while j3 < (atom.len() as i32 as i32) {
                out.push(atom[j3 as usize]);
                j3 += 1;
            }
            out.push(TOK_QMARK);
            out.push(0);
            out.push(0);
            wrote = true;
            q += 1;
        }
    }
    out.push(TOK_RPAREN);
    out.push(0);
    out.push(0);
    return out;
}

pub fn _shunting_yard(toks: &Vec<i32>, tlen: i32) -> Vec<i32> {
    let mut post: Vec<i32> = vec![];
    let mut op_stack: Vec<i32> = vec![];
    let mut osp: i32 = 0;
    let mut ti: i32 = 0;
    while (ti + 2) < tlen {
        let tag: i32 = toks[ti as usize];
        let a1: i32 = toks[(ti + 1) as usize];
        let a2: i32 = toks[(ti + 2) as usize];
        ti += 3;
        if _is_atom_tag(tag) {
            post.push(tag);
            post.push(a1);
            post.push(a2);
            continue;
        }
        if tag == TOK_STAR || tag == TOK_PLUS || tag == TOK_QMARK {
            post.push(tag);
            post.push(0);
            post.push(0);
            continue;
        }
        if tag == TOK_LPAREN {
            if osp < (op_stack.len() as i32 as i32) {
                op_stack[osp as usize] = TOK_LPAREN;
            } else {
                op_stack.push(TOK_LPAREN);
            }
            osp += 1;
            continue;
        }
        if tag == TOK_RPAREN {
            while osp > 0 {
                osp -= 1;
                let top: i32 = op_stack[osp as usize];
                if top == TOK_LPAREN {
                    break;
                }
                post.push(top);
                post.push(0);
                post.push(0);
            }
            continue;
        }
        if tag == TOK_ALT || tag == TOK_CONCAT {
            let p_cur: i32 = _tok_prec(tag);
            while osp > 0 {
                let top2: i32 = op_stack[(osp - 1) as usize];
                if top2 == TOK_LPAREN {
                    break;
                }
                if _tok_prec(top2) >= p_cur {
                    osp -= 1;
                    post.push(top2);
                    post.push(0);
                    post.push(0);
                } else {
                    break;
                }
            }
            if osp < (op_stack.len() as i32 as i32) {
                op_stack[osp as usize] = tag;
            } else {
                op_stack.push(tag);
            }
            osp += 1;
            continue;
        }
    }
    while osp > 0 {
        osp -= 1;
        let top3: i32 = op_stack[osp as usize];
        if top3 == TOK_LPAREN {
            return vec![] as Vec<i32>;
        }
        post.push(top3);
        post.push(0);
        post.push(0);
    }
    return post;
}

pub fn _build_nfa(post: &Vec<i32>, cset: &Vec<i32>) -> Vec<i32> {
    let mut states: Vec<i32> = vec![];
    let mut num_states: i32 = 0;
    let mut frag_s: Vec<i32> = vec![];
    let mut frag_e: Vec<i32> = vec![];
    let mut fsp: i32 = 0;
    let mut pi: i32 = 0;
    let plen: i32 = post.len() as i32;
    while (pi + 2) < plen {
        let ptag: i32 = post[pi as usize];
        let pa1: i32 = post[(pi + 1) as usize];
        let pa2: i32 = post[(pi + 2) as usize];
        pi += 3;
        if (num_states + 4) > MAX_STATES {
            return _invalid_nfa();
        }
        if _is_atom_tag(ptag) {
            let mut op_emit: i32 = ptag;
            if ptag == TOK_EPS {
                op_emit = OP_JMP;
            }
            num_states += 1;
            let sid: i32 = num_states;
            states.push(op_emit);
            states.push(pa1);
            states.push(pa2);
            states.push(0);
            states.push(0);
            if fsp < (frag_s.len() as i32 as i32) {
                frag_s[fsp as usize] = sid;
                frag_e[fsp as usize] = sid;
            } else {
                frag_s.push(sid);
                frag_e.push(sid);
            }
            fsp += 1;
            continue;
        }
        if ptag == TOK_CONCAT {
            if fsp < 2 {
                return _invalid_nfa();
            }
            let s2: i32 = frag_s[(fsp - 1) as usize];
            let e2: i32 = frag_e[(fsp - 1) as usize];
            let s1: i32 = frag_s[(fsp - 2) as usize];
            let mut e1: i32 = frag_e[(fsp - 2) as usize];
            fsp -= 2;
            states[(((e1 - 1) * 5) + 3) as usize] = s2;
            frag_s[fsp as usize] = s1;
            frag_e[fsp as usize] = e2;
            fsp += 1;
            continue;
        }
        if ptag == TOK_ALT {
            if fsp < 2 {
                return _invalid_nfa();
            }
            let s2a: i32 = frag_s[(fsp - 1) as usize];
            let mut e2a: i32 = frag_e[(fsp - 1) as usize];
            let s1a: i32 = frag_s[(fsp - 2) as usize];
            let mut e1a: i32 = frag_e[(fsp - 2) as usize];
            fsp -= 2;
            let sp: i32 = (num_states + 1);
            let jn: i32 = (num_states + 2);
            num_states += 2;
            states.push(OP_SPLIT);
            states.push(0);
            states.push(0);
            states.push(s1a);
            states.push(s2a);
            states.push(OP_JMP);
            states.push(0);
            states.push(0);
            states.push(0);
            states.push(0);
            states[(((e1a - 1) * 5) + 3) as usize] = jn;
            states[(((e2a - 1) * 5) + 3) as usize] = jn;
            frag_s[fsp as usize] = sp;
            frag_e[fsp as usize] = jn;
            fsp += 1;
            continue;
        }
        if fsp < 1 {
            return _invalid_nfa();
        }
        let s1u: i32 = frag_s[(fsp - 1) as usize];
        let mut e1u: i32 = frag_e[(fsp - 1) as usize];
        fsp -= 1;
        let sp_u: i32 = (num_states + 1);
        let jn_u: i32 = (num_states + 2);
        num_states += 2;
        states.push(OP_SPLIT);
        states.push(0);
        states.push(0);
        states.push(s1u);
        states.push(jn_u);
        states.push(OP_JMP);
        states.push(0);
        states.push(0);
        states.push(0);
        states.push(0);
        if ptag == TOK_STAR {
            states[(((e1u - 1) * 5) + 3) as usize] = sp_u;
            frag_s[fsp as usize] = sp_u;
            frag_e[fsp as usize] = jn_u;
            fsp += 1;
        } else {
            if ptag == TOK_PLUS {
                states[(((e1u - 1) * 5) + 3) as usize] = sp_u;
                frag_s[fsp as usize] = s1u;
                frag_e[fsp as usize] = jn_u;
                fsp += 1;
            } else {
                if ptag == TOK_QMARK {
                    states[(((e1u - 1) * 5) + 3) as usize] = jn_u;
                    frag_s[fsp as usize] = sp_u;
                    frag_e[fsp as usize] = jn_u;
                    fsp += 1;
                } else {
                    return _invalid_nfa();
                }
            }
        }
    }
    if fsp != 1 {
        return _invalid_nfa();
    }
    let start_state: i32 = frag_s[0 as usize];
    let mut end_state: i32 = frag_e[0 as usize];
    num_states += 1;
    let match_state: i32 = num_states;
    states.push(OP_MATCH);
    states.push(0);
    states.push(0);
    states.push(0);
    states.push(0);
    states[(((end_state - 1) * 5) + 3) as usize] = match_state;
    let mut out_nfa: Vec<i32> = vec![1, num_states, start_state, cset.len() as i32];
    let mut si: i32 = 0;
    while si < (states.len() as i32 as i32) {
        out_nfa.push(states[si as usize]);
        si += 1;
    }
    let mut ci: i32 = 0;
    while ci < (cset.len() as i32 as i32) {
        out_nfa.push(cset[ci as usize]);
        ci += 1;
    }
    return out_nfa;
}

pub fn compile_nfa(pattern: &Vec<i32>) -> Vec<i32> {
    let n: i32 = pattern.len() as i32;
    if n == 0 {
        return vec![1, 2, 1, 0, OP_JMP, 0, 0, 2, 0, OP_MATCH, 0, 0, 0, 0];
    }
    let mut toks: Vec<i32> = vec![];
    let mut tlen: i32 = 0;
    let mut cset: Vec<i32> = vec![];
    let mut group_starts: Vec<i32> = vec![];
    let mut gsp: i32 = 0;
    let mut i: i32 = 0;
    let mut prev_is_atom: bool = false;
    let mut last_is_quant: bool = false;
    let mut last_is_anchor: bool = false;
    let mut last_atom_start: i32 = 0;
    let mut last_atom_end: i32 = 0;
    while i < n {
        let c: i32 = pattern[i as usize];
        if c == 92 {
            if (i + 1) >= n {
                return _invalid_nfa();
            }
            let nxt: i32 = pattern[(i + 1) as usize];
            if prev_is_atom {
                if (tlen + 2) < (toks.len() as i32 as i32) {
                    toks[tlen as usize] = TOK_CONCAT;
                    toks[(tlen + 1) as usize] = 0;
                    toks[(tlen + 2) as usize] = 0;
                } else {
                    toks.push(TOK_CONCAT);
                    toks.push(0);
                    toks.push(0);
                }
                tlen += 3;
            }
            last_atom_start = tlen;
            let sk: i32 = _shorthand_tag(nxt);
            let mut lit_tag: i32 = sk;
            let mut lit_arg: i32 = 0;
            if sk == 0 {
                lit_tag = TOK_LIT;
                lit_arg = _escape_char_code(nxt);
            }
            if (tlen + 2) < (toks.len() as i32 as i32) {
                toks[tlen as usize] = lit_tag;
                toks[(tlen + 1) as usize] = lit_arg;
                toks[(tlen + 2) as usize] = 0;
            } else {
                toks.push(lit_tag);
                toks.push(lit_arg);
                toks.push(0);
            }
            tlen += 3;
            last_atom_end = tlen;
            prev_is_atom = true;
            last_is_quant = false;
            last_is_anchor = false;
            i += 2;
            continue;
        }
        if c == 91 {
            let parsed: Vec<i32> = _parse_char_class(pattern, i);
            if parsed[0 as usize] == 0 {
                return _invalid_nfa();
            }
            let next_i: i32 = parsed[1 as usize];
            let neg: i32 = parsed[2 as usize];
            let add_len: i32 = parsed[3 as usize];
            let c_off: i32 = cset.len() as i32;
            let mut k: i32 = 0;
            while k < add_len {
                cset.push(parsed[(4 + k) as usize]);
                k += 1;
            }
            if prev_is_atom {
                if (tlen + 2) < (toks.len() as i32 as i32) {
                    toks[tlen as usize] = TOK_CONCAT;
                    toks[(tlen + 1) as usize] = 0;
                    toks[(tlen + 2) as usize] = 0;
                } else {
                    toks.push(TOK_CONCAT);
                    toks.push(0);
                    toks.push(0);
                }
                tlen += 3;
            }
            last_atom_start = tlen;
            let mut cls_tag: i32 = TOK_CHARSET;
            if neg == 1 {
                cls_tag = TOK_NCHARSET;
            }
            if (tlen + 2) < (toks.len() as i32 as i32) {
                toks[tlen as usize] = cls_tag;
                toks[(tlen + 1) as usize] = c_off;
                toks[(tlen + 2) as usize] = add_len;
            } else {
                toks.push(cls_tag);
                toks.push(c_off);
                toks.push(add_len);
            }
            tlen += 3;
            last_atom_end = tlen;
            prev_is_atom = true;
            last_is_quant = false;
            last_is_anchor = false;
            i = next_i;
            continue;
        }
        if c == 40 {
            if prev_is_atom {
                if (tlen + 2) < (toks.len() as i32 as i32) {
                    toks[tlen as usize] = TOK_CONCAT;
                    toks[(tlen + 1) as usize] = 0;
                    toks[(tlen + 2) as usize] = 0;
                } else {
                    toks.push(TOK_CONCAT);
                    toks.push(0);
                    toks.push(0);
                }
                tlen += 3;
            }
            if gsp < (group_starts.len() as i32 as i32) {
                group_starts[gsp as usize] = tlen;
            } else {
                group_starts.push(tlen);
            }
            gsp += 1;
            if (tlen + 2) < (toks.len() as i32 as i32) {
                toks[tlen as usize] = TOK_LPAREN;
                toks[(tlen + 1) as usize] = 0;
                toks[(tlen + 2) as usize] = 0;
            } else {
                toks.push(TOK_LPAREN);
                toks.push(0);
                toks.push(0);
            }
            tlen += 3;
            prev_is_atom = false;
            last_is_quant = false;
            last_is_anchor = false;
            i += 1;
            if (i + 1) < n && pattern[i as usize] == 63 && pattern[(i + 1) as usize] == 58 {
                i += 2;
            }
            continue;
        }
        if c == 41 {
            if gsp == 0 {
                return _invalid_nfa();
            }
            if !(prev_is_atom) {
                if (tlen + 2) < (toks.len() as i32 as i32) {
                    toks[tlen as usize] = TOK_EPS;
                    toks[(tlen + 1) as usize] = 0;
                    toks[(tlen + 2) as usize] = 0;
                } else {
                    toks.push(TOK_EPS);
                    toks.push(0);
                    toks.push(0);
                }
                tlen += 3;
            }
            gsp -= 1;
            let gs: i32 = group_starts[gsp as usize];
            if (tlen + 2) < (toks.len() as i32 as i32) {
                toks[tlen as usize] = TOK_RPAREN;
                toks[(tlen + 1) as usize] = 0;
                toks[(tlen + 2) as usize] = 0;
            } else {
                toks.push(TOK_RPAREN);
                toks.push(0);
                toks.push(0);
            }
            tlen += 3;
            last_atom_start = gs;
            last_atom_end = tlen;
            prev_is_atom = true;
            last_is_quant = false;
            last_is_anchor = false;
            i += 1;
            continue;
        }
        if c == 124 {
            if !(prev_is_atom) {
                if (tlen + 2) < (toks.len() as i32 as i32) {
                    toks[tlen as usize] = TOK_EPS;
                    toks[(tlen + 1) as usize] = 0;
                    toks[(tlen + 2) as usize] = 0;
                } else {
                    toks.push(TOK_EPS);
                    toks.push(0);
                    toks.push(0);
                }
                tlen += 3;
            }
            if (tlen + 2) < (toks.len() as i32 as i32) {
                toks[tlen as usize] = TOK_ALT;
                toks[(tlen + 1) as usize] = 0;
                toks[(tlen + 2) as usize] = 0;
            } else {
                toks.push(TOK_ALT);
                toks.push(0);
                toks.push(0);
            }
            tlen += 3;
            prev_is_atom = false;
            last_is_quant = false;
            last_is_anchor = false;
            i += 1;
            continue;
        }
        if _is_quantifier_start(c) {
            if !(prev_is_atom) {
                return _invalid_nfa();
            }
            if last_is_anchor {
                return _invalid_nfa();
            }
            if last_is_quant {
                if c == 63 {
                    i += 1;
                    continue;
                }
                return _invalid_nfa();
            }
            if c == 42 || c == 43 || c == 63 {
                let mut q_tag: i32 = TOK_STAR;
                if c == 43 {
                    q_tag = TOK_PLUS;
                } else {
                    if c == 63 {
                        q_tag = TOK_QMARK;
                    }
                }
                if (tlen + 2) < (toks.len() as i32 as i32) {
                    toks[tlen as usize] = q_tag;
                    toks[(tlen + 1) as usize] = 0;
                    toks[(tlen + 2) as usize] = 0;
                } else {
                    toks.push(q_tag);
                    toks.push(0);
                    toks.push(0);
                }
                tlen += 3;
                i += 1;
            } else {
                let br: Vec<i32> = _parse_brace_quant(pattern, i);
                if br[0 as usize] == 0 {
                    return _invalid_nfa();
                }
                if tlen > (MAX_STATES * 3) {
                    return _invalid_nfa();
                }
                let rep: Vec<i32> = _build_repeat_slice(
                    &toks,
                    last_atom_start,
                    last_atom_end,
                    br[2 as usize],
                    br[3 as usize],
                    br[4 as usize],
                );
                tlen = last_atom_start;
                let mut ri: i32 = 0;
                while ri < (rep.len() as i32 as i32) {
                    if tlen < (toks.len() as i32 as i32) {
                        toks[tlen as usize] = rep[ri as usize];
                    } else {
                        toks.push(rep[ri as usize]);
                    }
                    tlen += 1;
                    ri += 1;
                }
                last_atom_end = tlen;
                i = br[1 as usize];
            }
            prev_is_atom = true;
            last_is_quant = true;
            last_is_anchor = false;
            continue;
        }
        if prev_is_atom {
            if (tlen + 2) < (toks.len() as i32 as i32) {
                toks[tlen as usize] = TOK_CONCAT;
                toks[(tlen + 1) as usize] = 0;
                toks[(tlen + 2) as usize] = 0;
            } else {
                toks.push(TOK_CONCAT);
                toks.push(0);
                toks.push(0);
            }
            tlen += 3;
        }
        last_atom_start = tlen;
        let mut a_tag: i32 = TOK_LIT;
        let mut a_arg: i32 = c;
        if c == 46 {
            a_tag = TOK_ANY;
            a_arg = 0;
            last_is_anchor = false;
        } else {
            if c == 94 {
                a_tag = TOK_ANCHOR_START;
                a_arg = 0;
                last_is_anchor = true;
            } else {
                if c == 36 {
                    a_tag = TOK_ANCHOR_END;
                    a_arg = 0;
                    last_is_anchor = true;
                } else {
                    last_is_anchor = false;
                }
            }
        }
        if (tlen + 2) < (toks.len() as i32 as i32) {
            toks[tlen as usize] = a_tag;
            toks[(tlen + 1) as usize] = a_arg;
            toks[(tlen + 2) as usize] = 0;
        } else {
            toks.push(a_tag);
            toks.push(a_arg);
            toks.push(0);
        }
        tlen += 3;
        last_atom_end = tlen;
        prev_is_atom = true;
        last_is_quant = false;
        i += 1;
    }
    if gsp != 0 {
        return _invalid_nfa();
    }
    if !(prev_is_atom) {
        if (tlen + 2) < (toks.len() as i32 as i32) {
            toks[tlen as usize] = TOK_EPS;
            toks[(tlen + 1) as usize] = 0;
            toks[(tlen + 2) as usize] = 0;
        } else {
            toks.push(TOK_EPS);
            toks.push(0);
            toks.push(0);
        }
        tlen += 3;
    }
    let post: Vec<i32> = _shunting_yard(&toks, tlen);
    if (post.len() as i32 as i32) == 0 {
        return _invalid_nfa();
    }
    return _build_nfa(&post, &cset);
}

pub fn _nfa_sim(nfa: &Vec<i32>, text: &Vec<i32>, start_pos: i32, require_end: bool) -> i32 {
    if !(is_valid_nfa(nfa)) {
        return 0;
    }
    let num_states: i32 = nfa[1 as usize];
    let start_state: i32 = nfa[2 as usize];
    if num_states == 0 {
        return 0;
    }
    if start_state == 0 || start_state > num_states {
        return 0;
    }
    let tlen: i32 = text.len() as i32;
    if start_pos > tlen {
        return 0;
    }
    let cbase: i32 = (4 + (num_states * 5));
    let mut vis: Vec<i32> = vec![];
    let mut vi: i32 = 0;
    while vi < num_states {
        vis.push(0);
        vi += 1;
    }
    let mut gen: i32 = 1;
    let mut cur: Vec<i32> = vec![];
    let mut work: Vec<i32> = vec![start_state];
    let mut best: i32 = 0;
    let mut pos: i32 = start_pos;
    loop {
        let mut wi: i32 = 0;
        while wi < (work.len() as i32 as i32) {
            let mut s: i32 = work[wi as usize];
            wi += 1;
            if s == 0 || s > num_states {
                continue;
            }
            if vis[(s - 1) as usize] == gen {
                continue;
            }
            vis[(s - 1) as usize] = gen;
            let off: i32 = (4 + ((s - 1) * 5));
            let op: i32 = nfa[off as usize];
            if op == OP_MATCH {
                if !(require_end) || pos == tlen {
                    best = (pos + 1);
                }
            } else {
                if op == OP_JMP {
                    let o1: i32 = nfa[(off + 3) as usize];
                    if o1 != 0 {
                        work.push(o1);
                    }
                } else {
                    if op == OP_SPLIT {
                        let o1s: i32 = nfa[(off + 3) as usize];
                        let o2s: i32 = nfa[(off + 4) as usize];
                        if o1s != 0 {
                            work.push(o1s);
                        }
                        if o2s != 0 {
                            work.push(o2s);
                        }
                    } else {
                        if op == OP_ANCHOR_START {
                            if pos == 0 {
                                let o1a: i32 = nfa[(off + 3) as usize];
                                if o1a != 0 {
                                    work.push(o1a);
                                }
                            }
                        } else {
                            if op == OP_ANCHOR_END {
                                if pos == tlen {
                                    let o1e: i32 = nfa[(off + 3) as usize];
                                    if o1e != 0 {
                                        work.push(o1e);
                                    }
                                }
                            } else {
                                cur.push(s);
                            }
                        }
                    }
                }
            }
        }
        if pos >= tlen {
            break;
        }
        if (cur.len() as i32 as i32) == 0 {
            break;
        }
        let ch: i32 = text[pos as usize];
        let mut next_work: Vec<i32> = vec![];
        let mut ci: i32 = 0;
        while ci < (cur.len() as i32 as i32) {
            let cs: i32 = cur[ci as usize];
            let coff: i32 = (4 + ((cs - 1) * 5));
            if _state_matches_char(nfa, cbase, coff, ch) {
                let nxt_s: i32 = nfa[(coff + 3) as usize];
                if nxt_s != 0 {
                    next_work.push(nxt_s);
                }
            }
            ci += 1;
        }
        cur = vec![] as Vec<i32>;
        work = next_work;
        pos += 1;
        gen += 1;
    }

    return best;
}

pub fn nfa_match_prefix(nfa: &Vec<i32>, text: &Vec<i32>) -> i32 {
    return _nfa_sim(nfa, text, 0, false);
}

pub fn nfa_match_at(nfa: &Vec<i32>, text: &Vec<i32>, start_pos: i32) -> i32 {
    return _nfa_sim(nfa, text, start_pos, false);
}

pub fn nfa_match_bool(nfa: &Vec<i32>, text: &Vec<i32>) -> bool {
    return _nfa_sim(nfa, text, 0, false) > 0;
}

pub fn nfa_fullmatch(nfa: &Vec<i32>, text: &Vec<i32>) -> bool {
    return _nfa_sim(nfa, text, 0, true) > 0;
}

pub fn nfa_search_span(nfa: &Vec<i32>, text: &Vec<i32>, from_pos: i32) -> Vec<i32> {
    if !(is_valid_nfa(nfa)) {
        return vec![] as Vec<i32>;
    }
    let tlen: i32 = text.len() as i32;
    let mut pos: i32 = from_pos;
    while pos <= tlen {
        let res: i32 = _nfa_sim(nfa, text, pos, false);
        if res > 0 {
            return vec![pos, (res - 1)];
        }
        pos += 1;
    }
    return vec![] as Vec<i32>;
}

pub fn nfa_findall_spans(nfa: &Vec<i32>, text: &Vec<i32>) -> Vec<i32> {
    let mut out: Vec<i32> = vec![];
    if !(is_valid_nfa(nfa)) {
        return out;
    }
    let tlen: i32 = text.len() as i32;
    let mut pos: i32 = 0;
    while pos <= tlen {
        let sp: Vec<i32> = nfa_search_span(nfa, text, pos);
        if (sp.len() as i32 as i32) != 2 {
            break;
        }
        let ms: i32 = sp[0 as usize];
        let me: i32 = sp[1 as usize];
        out.push(ms);
        out.push(me);
        if me == ms {
            if ms >= tlen {
                break;
            }
            pos = (ms + 1);
        } else {
            pos = me;
        }
    }
    return out;
}

pub fn check_lit_and_prefix() -> bool {
    let nfa: Vec<i32> = compile_nfa(&vec![97, 98, 99]);
    if !(is_valid_nfa(&nfa)) {
        return false;
    }
    if nfa_match_prefix(&nfa, &vec![97, 98, 99, 100]) != 4 {
        return false;
    }
    if nfa_fullmatch(&nfa, &vec![97, 98, 99, 100]) {
        return false;
    }
    if !(nfa_fullmatch(&nfa, &vec![97, 98, 99])) {
        return false;
    }
    if nfa_match_prefix(&nfa, &vec![97, 98]) != 0 {
        return false;
    }
    return true;
}

pub fn check_wildcard_and_anchors() -> bool {
    let nfa: Vec<i32> = compile_nfa(&vec![94, 97, 46, 99, 36]);
    if !(nfa_match_bool(&nfa, &vec![97, 120, 99])) {
        return false;
    }
    if nfa_match_bool(&nfa, &vec![97, 10, 99]) {
        return false;
    }
    if nfa_match_bool(&nfa, &vec![97, 120, 99, 100]) {
        return false;
    }
    if nfa_match_bool(&nfa, &vec![120, 97, 120, 99]) {
        return false;
    }
    return true;
}

pub fn check_quantifiers() -> bool {
    let nfa_star: Vec<i32> = compile_nfa(&vec![97, 98, 42, 99]);
    if !(nfa_fullmatch(&nfa_star, &vec![97, 99])) {
        return false;
    }
    if !(nfa_fullmatch(&nfa_star, &vec![97, 98, 98, 99])) {
        return false;
    }
    let nfa_plus: Vec<i32> = compile_nfa(&vec![97, 98, 43, 99]);
    if nfa_fullmatch(&nfa_plus, &vec![97, 99]) {
        return false;
    }
    if !(nfa_fullmatch(&nfa_plus, &vec![97, 98, 99])) {
        return false;
    }
    let nfa_q: Vec<i32> = compile_nfa(&vec![97, 98, 63, 99]);
    if !(nfa_fullmatch(&nfa_q, &vec![97, 99])) {
        return false;
    }
    if !(nfa_fullmatch(&nfa_q, &vec![97, 98, 99])) {
        return false;
    }
    if nfa_fullmatch(&nfa_q, &vec![97, 98, 98, 99]) {
        return false;
    }
    let nfa_br: Vec<i32> = compile_nfa(&vec![92, 100, 123, 51, 125]);
    if !(nfa_fullmatch(&nfa_br, &vec![49, 50, 51])) {
        return false;
    }
    if nfa_fullmatch(&nfa_br, &vec![49, 50]) {
        return false;
    }
    return true;
}

pub fn check_classes_and_alt() -> bool {
    let nfa_cls: Vec<i32> = compile_nfa(&vec![91, 97, 45, 122, 93, 43]);
    if !(nfa_fullmatch(&nfa_cls, &vec![104, 105])) {
        return false;
    }
    if nfa_fullmatch(&nfa_cls, &vec![49, 50]) {
        return false;
    }
    let nfa_alt: Vec<i32> = compile_nfa(&vec![40, 97, 124, 98, 41, 99]);
    if !(nfa_fullmatch(&nfa_alt, &vec![97, 99])) {
        return false;
    }
    if !(nfa_fullmatch(&nfa_alt, &vec![98, 99])) {
        return false;
    }
    if nfa_fullmatch(&nfa_alt, &vec![99, 99]) {
        return false;
    }
    return true;
}

pub fn check_invalid_patterns() -> bool {
    if is_valid_nfa(&compile_nfa(&vec![42, 97])) {
        return false;
    }
    if is_valid_nfa(&compile_nfa(&vec![97, 91])) {
        return false;
    }
    if is_valid_nfa(&compile_nfa(&vec![40, 97])) {
        return false;
    }
    if is_valid_nfa(&compile_nfa(&vec![97, 41])) {
        return false;
    }
    if is_valid_nfa(&compile_nfa(&vec![97, 123, 51, 44, 50, 125])) {
        return false;
    }
    return true;
}

pub fn check_search_and_zero_len() -> bool {
    let nfa_d: Vec<i32> = compile_nfa(&vec![92, 100, 43]);
    let sp: Vec<i32> = nfa_search_span(&nfa_d, &vec![97, 49, 50, 98, 51, 52], 0);
    if (sp.len() as i32 as i32) != 2 {
        return false;
    }
    if sp[0 as usize] != 1 || sp[1 as usize] != 3 {
        return false;
    }
    let fa: Vec<i32> = nfa_findall_spans(&nfa_d, &vec![97, 49, 50, 98, 51, 52]);
    if (fa.len() as i32 as i32) != 4 {
        return false;
    }
    if fa[0 as usize] != 1 || fa[1 as usize] != 3 || fa[2 as usize] != 4 || fa[3 as usize] != 6 {
        return false;
    }
    let nfa_z: Vec<i32> = compile_nfa(&vec![97, 42]);
    let fz: Vec<i32> = nfa_findall_spans(&nfa_z, &vec![98, 98]);
    if (fz.len() as i32 as i32) != 6 {
        return false;
    }
    if fz[0 as usize] != 0 || fz[1 as usize] != 0 || fz[4 as usize] != 2 || fz[5 as usize] != 2 {
        return false;
    }
    return true;
}

pub fn lemma_char_predicates() -> bool {
    return is_digit(48)
        && is_digit(57)
        && !(is_digit(65))
        && is_word_char(95)
        && is_word_char(122)
        && is_space_char(32)
        && is_space_char(10);
}

pub fn lemma_lit_and_prefix() -> bool {
    return check_lit_and_prefix();
}

pub fn lemma_wildcard_and_anchors() -> bool {
    return check_wildcard_and_anchors();
}

pub fn lemma_quantifiers() -> bool {
    return check_quantifiers();
}

pub fn lemma_classes_and_alt() -> bool {
    return check_classes_and_alt();
}

pub fn lemma_invalid_patterns() -> bool {
    return check_invalid_patterns();
}

pub fn lemma_search_and_zero_len() -> bool {
    return check_search_and_zero_len();
}

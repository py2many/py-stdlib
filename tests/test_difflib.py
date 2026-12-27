import difflib as py_difflib

import pytest

from stdlib import difflib as my_difflib


def test_sequence_matcher_strings():
    pairs = [
        ("", ""),
        ("", "abc"),
        ("abc", ""),
        ("abcd", "abcd"),
        ("abcd", "bcde"),
        ("abab", "baba"),
        ("private Thread currentThread;", "private volatile Thread currentThread;"),
        ("tide", "diet"),
        ("kitten", "sitting"),
        ("abxcd", "abycd"),
    ]
    for a, b in pairs:
        ms = my_difflib.SequenceMatcher(None, a, b)
        ps = py_difflib.SequenceMatcher(None, a, b)
        assert tuple(ms.find_longest_match()) == tuple(ps.find_longest_match()), (a, b)
        assert [tuple(m) for m in ms.get_matching_blocks()] == [
            tuple(m) for m in ps.get_matching_blocks()
        ], (a, b)
        assert ms.get_opcodes() == ps.get_opcodes(), (a, b)
        assert ms.ratio() == pytest.approx(ps.ratio()), (a, b)
        assert ms.quick_ratio() == pytest.approx(ps.quick_ratio()), (a, b)
        assert ms.real_quick_ratio() == pytest.approx(ps.real_quick_ratio()), (a, b)


def test_sequence_matcher_set_seqs_and_subrange():
    ms = my_difflib.SequenceMatcher()
    ps = py_difflib.SequenceMatcher()
    ms.set_seq1("hello world")
    ps.set_seq1("hello world")
    ms.set_seq2("yellow word")
    ps.set_seq2("yellow word")
    assert tuple(ms.find_longest_match(1, 9, 1, 9)) == tuple(
        ps.find_longest_match(1, 9, 1, 9)
    )
    assert ms.ratio() == pytest.approx(ps.ratio())

    ms_b = my_difflib.SequenceMatcher(None, b"abcdef", b"zbcdey")
    ps_b = py_difflib.SequenceMatcher(None, b"abcdef", b"zbcdey")
    assert [tuple(m) for m in ms_b.get_matching_blocks()] == [
        tuple(m) for m in ps_b.get_matching_blocks()
    ]
    assert ms_b.ratio() == pytest.approx(ps_b.ratio())


def test_sequence_matcher_ints_and_generic_with_junk():
    a = [1, 2, 3, 4, 5, 6]
    b = [1, 2, 9, 4, 5, 7]
    ms = my_difflib.SequenceMatcher(None, a, b)
    ps = py_difflib.SequenceMatcher(None, a, b)
    assert [tuple(m) for m in ms.get_matching_blocks()] == [
        tuple(m) for m in ps.get_matching_blocks()
    ]
    assert ms.get_opcodes() == ps.get_opcodes()
    assert ms.ratio() == pytest.approx(ps.ratio())

    # isjunk fallback
    ms_j = my_difflib.SequenceMatcher(lambda x: x == " ", "a b c", "a  b c")
    ps_j = py_difflib.SequenceMatcher(lambda x: x == " ", "a b c", "a  b c")
    assert ms_j.get_opcodes() == ps_j.get_opcodes()
    assert ms_j.ratio() == pytest.approx(ps_j.ratio())


def test_sequence_matcher_match_type():
    m = my_difflib.Match(1, 2, 3)
    assert m.a == 1 and m.b == 2 and m.size == 3


def test_unified_diff_differential():
    a = ["one\n", "two\n", "three\n", "four\n"]
    b = ["zero\n", "one\n", "three\n", "four\n", "five\n"]
    assert list(
        my_difflib.unified_diff(a, b, fromfile="a.txt", tofile="b.txt", n=2)
    ) == list(py_difflib.unified_diff(a, b, fromfile="a.txt", tofile="b.txt", n=2))

    # Identical sequences produce empty diff
    assert list(my_difflib.unified_diff(a, a)) == list(py_difflib.unified_diff(a, a))

    # With dates and custom lineterm
    a2 = ["alpha", "beta", "gamma"]
    b2 = ["alpha", "BETA", "gamma", "delta"]
    assert list(
        my_difflib.unified_diff(
            a2,
            b2,
            fromfile="old",
            tofile="new",
            fromfiledate="2026-01-01",
            tofiledate="2026-01-02",
            lineterm="",
        )
    ) == list(
        py_difflib.unified_diff(
            a2,
            b2,
            fromfile="old",
            tofile="new",
            fromfiledate="2026-01-01",
            tofiledate="2026-01-02",
            lineterm="",
        )
    )


def test_get_close_matches_differential():
    words = ["ape", "apple", "peach", "puppy", "apply", "app"]
    for query in ["appel", "aple", "pech", "zzz"]:
        for n in (1, 3, 5):
            for cutoff in (0.0, 0.5, 0.6, 0.9):
                assert my_difflib.get_close_matches(
                    query, words, n=n, cutoff=cutoff
                ) == py_difflib.get_close_matches(query, words, n=n, cutoff=cutoff)

    with pytest.raises(ValueError):
        my_difflib.get_close_matches("a", words, n=0)
    with pytest.raises(ValueError):
        my_difflib.get_close_matches("a", words, cutoff=1.5)
    with pytest.raises(ValueError):
        my_difflib.get_close_matches("a", words, cutoff=-0.1)

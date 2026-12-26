import time

import pytest

from stdlib import re
from stdlib.re import CompiledRegex


def test_match_simple_pattern(regex_matcher):
    """Test matching a simple pattern."""
    assert regex_matcher(r"^\d{3}-\d{2}-\d{4}$", "123-45-6789") == True
    assert regex_matcher(r"^\d{3}-\d{2}-\d{4}$", "123-456-789") == False


def test_match_email(regex_matcher):
    """Test matching an email address."""
    assert (
        regex_matcher(
            r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", "test@example.com"
        )
        == True
    )
    assert (
        regex_matcher(
            r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", "invalid-email"
        )
        == False
    )


def test_match_empty_string(regex_matcher):
    """Test matching an empty string."""
    assert regex_matcher(r"^$", "") == True
    assert regex_matcher(r"^$", "not empty") == False


def test_match_invalid_pattern(regex_matcher):
    """Test matching with an invalid regex pattern."""
    assert (
        regex_matcher(r"invalid[", "text") == False
    )  # Invalid pattern should return False


def test_match_case_sensitive(regex_matcher):
    """Test case-sensitive matching."""
    assert regex_matcher(r"hello", "hello") == True
    assert regex_matcher(r"hello", "HELLO") == False


def test_match_with_anchors(regex_matcher):
    """Test matching with CPython prefix semantics and anchors (^ and $)."""
    # CPython re.match checks for a match at the beginning of the string
    assert regex_matcher(r"start", "start of the text") == True
    assert regex_matcher(r"end", "text ends with end") == False
    assert regex_matcher(r"exact", "exact") == True
    assert regex_matcher(r"exact", "not exact") == False
    assert regex_matcher(r"^exact$", "exact") == True
    assert regex_matcher(r"^exact$", "exact!") == False


# Test valid regex compilation and matching
def test_valid_regex():
    regex = CompiledRegex(r"\d+")  # Compile a regex pattern for digits
    assert regex.match("123") is True  # Should match
    assert regex.match("abc") is False  # Should not match


# Test invalid regex pattern
def test_invalid_regex():
    with pytest.raises(ValueError, match="Invalid regex pattern"):
        CompiledRegex(r"*invalid*")  # Invalid regex pattern


# Test matching with a compiled regex
def test_match_compiled():
    regex = CompiledRegex(r"[A-Za-z]+")  # Compile a regex pattern for letters
    assert regex.match("Hello") is True  # Should match
    assert regex.match("123") is False  # Should not match


# Test multiple regex instances
def test_multiple_regex_instances():
    regex1 = CompiledRegex(r"\d{3}")  # Compile a regex pattern for exactly 3 digits
    regex2 = CompiledRegex(r"[a-z]+")  # Compile a regex pattern for lowercase letters

    assert regex1.match("123") is True  # Should match
    assert regex1.match("12") is False  # Should not match

    assert regex2.match("abc") is True  # Should match
    assert regex2.match("ABC") is False  # Should not match


# Test releasing compiled regex
def test_release_compiled():
    regex = CompiledRegex(r"\w+")  # Compile a regex pattern for word characters
    assert regex.match("word") is True  # Should match
    del regex  # Release the compiled regex


# Test edge cases
def test_edge_cases():
    # Empty pattern matches at start of any string (CPython semantics)
    regex = CompiledRegex(r"")
    assert regex.match("") is True
    assert regex.match("a") is True
    assert regex.fullmatch("") is True
    assert regex.fullmatch("a") is False

    # Complex pattern
    regex = CompiledRegex(
        r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$"
    )  # Email regex
    assert regex.match("test@example.com") is True  # Should match
    assert regex.match("invalid-email") is False  # Should not match


# Fixture to create a CompiledRegex object for testing
@pytest.fixture
def compiled_regex():
    return CompiledRegex(r"\d+")


# Test cases for the `search` method
def test_search_found(compiled_regex):
    text = "There are 123 apples and 456 oranges."
    result = compiled_regex.search(text)
    assert result == "123"  # First match should be "123"


def test_search_not_found(compiled_regex):
    text = "There are no numbers here."
    result = compiled_regex.search(text)
    assert result is None  # No match should return None


# Test cases for the `findall` method
def test_findall_multiple_matches(compiled_regex):
    text = "There are 123 apples and 456 oranges."
    result = compiled_regex.findall(text)
    assert result == ["123", "456"]  # All matches should be returned


def test_findall_no_matches(compiled_regex):
    text = "There are no numbers here."
    result = compiled_regex.findall(text)
    assert result == []  # No matches should return an empty list


def test_findall_empty_string(compiled_regex):
    text = ""
    result = compiled_regex.findall(text)
    assert result == []  # Empty string should return an empty list


# Test cases for the `sub` method
def test_sub_single_replacement(compiled_regex):
    text = "There are 123 apples."
    result = compiled_regex.sub("NUM", text)
    assert result == "There are NUM apples."  # Single replacement


def test_sub_multiple_replacements(compiled_regex):
    text = "There are 123 apples and 456 oranges."
    result = compiled_regex.sub("NUM", text)
    assert result == "There are NUM apples and NUM oranges."  # Multiple replacements


def test_sub_no_matches(compiled_regex):
    text = "There are no numbers here."
    result = compiled_regex.sub("NUM", text)
    assert result == text  # No matches, original text should be returned


def test_sub_empty_string(compiled_regex):
    text = ""
    result = compiled_regex.sub("NUM", text)
    assert result == ""  # Empty string should remain unchanged


# Edge case: Invalid regex pattern
def test_invalid_regex_pattern():
    with pytest.raises(ValueError):
        CompiledRegex(r"*invalid")  # Invalid regex pattern should raise ValueError
    with pytest.raises(ValueError):
        CompiledRegex(r"(unclosed")
    with pytest.raises(ValueError):
        CompiledRegex(r"stray)")
    with pytest.raises(ValueError):
        CompiledRegex(r"a{5,2}")
    with pytest.raises(ValueError):
        CompiledRegex(r"a{abc}")


# ── Module-level API & Thompson NFA tests ────────────────────────


def test_module_level_apis():
    p = re.compile(r"(cat|dog)+")
    assert p.match("catdog!") is True
    assert p.fullmatch("catdog") is True
    assert p.fullmatch("catdog!") is False

    assert re.fullmatch(r"\d{3}", "123") is True
    assert re.fullmatch(r"\d{3}", "1234") is False
    assert re.search(r"cat|dog", "my dog ran") == "dog"
    assert re.search(r"cat|dog", "my bird ran") is None
    assert re.findall(r"cat|dog", "cat and dog and cat") == ["cat", "dog", "cat"]
    assert re.sub(r"cat|dog", "pet", "cat and dog") == "pet and pet"


def test_quantifiers_and_classes():
    assert re.findall(r"a{2,4}", "a aa aaa aaaa aaaaa") == [
        "aa",
        "aaa",
        "aaaa",
        "aaaa",
    ]
    assert re.findall(r"[^0-9]+", "a1b23cd4") == ["a", "b", "cd"]
    assert re.findall(r"\s+", "a  b\tc\nd") == ["  ", "\t", "\n"]
    assert re.fullmatch(r"[a-z]{2,}", "hi") is True
    assert re.fullmatch(r"[a-z]{2,}", "h") is False
    assert re.fullmatch(r"a\.b\-c", "a.b-c") is True
    assert re.fullmatch(r"a\.b\-c", "axb-c") is False
    assert re.fullmatch(r"(?:foo|bar)\d?", "bar7") is True
    assert re.fullmatch(r"a.c", "a\nc") is False


def test_zero_length_matches():
    assert re.findall(r"a*", "bb") == ["", "", ""]
    assert re.sub(r"a*", "X", "bb") == "XbXbX"
    assert re.findall(r"a*", "aba") == ["a", "", "a", ""]
    assert re.search(r"", "abc") == ""


def test_utf8_and_redos_resistance():
    # Unicode wildcard matching must preserve valid UTF-8
    assert re.search(r"c.f", "café") == "caf"
    assert re.search(r"caf.", "café!") == "café"
    assert re.findall(r".", "aéb") == ["a", "é", "b"]

    # Classic catastrophic backtracking input: (a?)^25 + a^25 on "a"^25
    # Thompson NFA guarantees O(states * len(text)) linear time!
    n = 25
    pattern = ("a?" * n) + ("a" * n)
    text = "a" * n
    t0 = time.monotonic()
    assert re.fullmatch(pattern, text) is True
    elapsed = time.monotonic() - t0
    assert elapsed < 1.0, f"NFA took too long: {elapsed:.3f}s"

"""Comprehensive differential tests comparing stdlib.json against CPython json."""

import io
import json as cpy_json
import math

import pytest

from stdlib import json as py_json


class TestJSONLoadsDifferential:
    @pytest.mark.parametrize(
        "doc",
        [
            "null",
            "true",
            "false",
            "0",
            "-0",
            "42",
            "-123456789012345678901234567890",
            "3.141592653589793",
            "-0.5",
            "1e10",
            "1E-10",
            "1.5e+2",
            '""',
            '"hello world"',
            '"a\\"b\\\\c\\/d\\be\\ff\\ng\\rh\\ti"',
            '"\\u0041\\u00e9\\u4e2d"',
            '"\\ud83d\\ude00"',
            '"emoji: \\ud83d\\ude80 and caf\\u00e9"',
            '"\\ud800"',
            "[]",
            "{}",
            "[1, 2, 3, true, false, null]",
            '{"a": [1, true, null, "hi\\n"], "b": {"c": -3.5}}',
            ' \t\r\n { "k" : [ 1 , 2 , { "x" : "y" } ] } \n ',
            '{"unicode": "日本語 🚀 café"}',
        ],
    )
    def test_valid_loads_match_cpython(self, doc):
        assert py_json.loads(doc) == cpy_json.loads(doc)

    def test_loads_bytes_and_bytearray(self):
        raw = '{"a": 1, "b": "café"}'.encode("utf-8")
        assert py_json.loads(raw) == cpy_json.loads(raw)
        assert py_json.loads(bytearray(raw)) == cpy_json.loads(bytearray(raw))

    def test_loads_utf16_and_utf32_bytes(self):
        src = '{"hello": "world"}'
        for enc in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            raw = src.encode(enc)
            assert py_json.loads(raw) == cpy_json.loads(raw)

    def test_loads_constants(self):
        assert math.isnan(py_json.loads("NaN"))
        assert math.isinf(py_json.loads("Infinity")) and py_json.loads("Infinity") > 0
        assert math.isinf(py_json.loads("-Infinity")) and py_json.loads("-Infinity") < 0

    def test_loads_hooks(self):
        assert py_json.loads("1.25", parse_float=lambda s: f"F:{s}") == "F:1.25"
        assert py_json.loads("99", parse_int=lambda s: f"I:{s}") == "I:99"
        assert py_json.loads(
            "[NaN, Infinity, -Infinity]", parse_constant=lambda s: s
        ) == ["NaN", "Infinity", "-Infinity"]
        obj = py_json.loads(
            '{"a": 1, "b": {"c": 2}}',
            object_hook=lambda d: {k.upper(): v for k, v in d.items()},
        )
        assert obj == {"A": 1, "B": {"C": 2}}
        pairs = py_json.loads(
            '{"z": 1, "a": 2}', object_pairs_hook=lambda ps: tuple(ps)
        )
        assert pairs == (("z", 1), ("a", 2))

    @pytest.mark.parametrize(
        "bad",
        [
            "",
            "   ",
            "[1,]",
            '{"a": 1,}',
            "{a: 1}",
            '{"a"}',
            '{"a":}',
            "01",
            "-01",
            "1.",
            ".5",
            "-",
            "1e",
            "1e+",
            "tru",
            "fals",
            "nul",
            "1 2",
            '"unterminated',
            '"bad\\escape"',
            '"bad\\u123g"',
            '"raw\nnewline"',
            '"raw\x00nul"',
            "{]",
            "[}",
            "\ufeff{}",
        ],
    )
    def test_invalid_loads_raise_json_decode_error(self, bad):
        with pytest.raises(py_json.JSONDecodeError) as exc_info:
            py_json.loads(bad)
        err = exc_info.value
        assert isinstance(err, ValueError)
        assert err.doc == bad
        assert err.lineno >= 1
        assert err.colno >= 1
        assert err.pos >= 0

    def test_loads_error_line_col_tracking(self):
        doc = '{\n  "a": 1,\n  "b": [1, ]\n}'
        with pytest.raises(py_json.JSONDecodeError) as exc_info:
            py_json.loads(doc)
        err = exc_info.value
        assert err.lineno == 3
        assert err.colno == 12
        assert err.pos == doc.index("]")

    def test_loads_type_error(self):
        with pytest.raises(TypeError):
            py_json.loads(123)

    def test_loads_deep_nesting_limit(self):
        deep = "[" * 600 + "]" * 600
        with pytest.raises(py_json.JSONDecodeError):
            py_json.loads(deep)


class TestJSONDumpsDifferential:
    @pytest.mark.parametrize(
        "obj",
        [
            None,
            True,
            False,
            0,
            42,
            -98765432109876543210,
            3.14,
            -0.0,
            1e20,
            "",
            'hello "world" \\ \b\f\n\r\t \x00\x1f',
            "café 日本語 🚀",
            [],
            {},
            [1, (2, 3), {"a": [True, False, None]}],
            {1: "one", True: "yes", None: "nil", 2.5: "two-half"},  # noqa: F601
        ],
    )
    def test_dumps_matches_cpython_default(self, obj):
        assert py_json.dumps(obj) == cpy_json.dumps(obj)
        assert py_json.dumps(obj, ensure_ascii=False) == cpy_json.dumps(
            obj, ensure_ascii=False
        )

    def test_dumps_indent_and_sort_keys_and_separators(self):
        obj = {"z": [1, 2, {"b": True, "a": None}], "a": "hello", "m": []}
        assert py_json.dumps(obj, indent=2) == cpy_json.dumps(obj, indent=2)
        assert py_json.dumps(obj, indent=0) == cpy_json.dumps(obj, indent=0)
        assert py_json.dumps(obj, indent="\t", sort_keys=True) == cpy_json.dumps(
            obj, indent="\t", sort_keys=True
        )
        assert py_json.dumps(obj, separators=(",", ":")) == cpy_json.dumps(
            obj, separators=(",", ":")
        )
        assert py_json.dumps(
            obj, indent=2, separators=(",", ": "), sort_keys=True
        ) == cpy_json.dumps(obj, indent=2, separators=(",", ": "), sort_keys=True)

    def test_dumps_allow_nan(self):
        vals = [float("nan"), float("inf"), float("-inf")]
        assert py_json.dumps(vals) == cpy_json.dumps(vals)
        with pytest.raises(ValueError, match="Out of range float values"):
            py_json.dumps(vals, allow_nan=False)
        with pytest.raises(ValueError, match="Out of range float values"):
            py_json.dumps({float("nan"): 1}, allow_nan=False)

    def test_dumps_skipkeys_and_default_and_circular(self):
        d = {(1, 2): "bad", "ok": 42}
        with pytest.raises(TypeError):
            py_json.dumps(d)
        assert py_json.dumps(d, skipkeys=True) == cpy_json.dumps(d, skipkeys=True)

        assert py_json.dumps({1, 2}, default=lambda o: sorted(o)) == cpy_json.dumps(
            {1, 2}, default=lambda o: sorted(o)
        )

        with pytest.raises(TypeError):
            py_json.dumps(object())

        cyc = []
        cyc.append(cyc)
        with pytest.raises(ValueError, match="Circular reference"):
            py_json.dumps(cyc)

        cyc_d = {}
        cyc_d["self"] = cyc_d
        with pytest.raises(ValueError, match="Circular reference"):
            py_json.dumps(cyc_d)

    def test_dumps_lone_surrogate_roundtrip(self):
        for s in ("\ud800", "a\ud800b", "😀\udc00"):
            dumped = py_json.dumps(s)
            assert dumped == cpy_json.dumps(s)
            assert py_json.loads(dumped) == s


class TestJSONLoadDump:
    def test_dump_and_load_roundtrip(self):
        payload = {
            "name": "py-stdlib",
            "version": 1,
            "verified": True,
            "tags": ["lean4", "rust", "cffi"],
            "nested": {"pi": 3.14159, "empty": None},
        }
        buf = io.StringIO()
        py_json.dump(payload, buf, indent=2, sort_keys=True)
        buf.seek(0)
        assert py_json.load(buf) == payload

    def test_load_from_bytesio(self):
        buf = io.BytesIO(b'{"x": [1, 2, 3]}')
        assert py_json.load(buf) == {"x": [1, 2, 3]}


class TestJSONFFISmoke:
    def test_ffi_validate_escape_unescape(self):
        ffi, lib = py_json._ffi, py_json._lib
        from stdlib._cffi_util import take_buf

        assert lib.py_json_validate(b'{"a":[1,true,null,"hi\\n"]}', 26) is True
        assert lib.py_json_validate(b"[1,]", 4) is False

        raw = b'a"b\\c\n\t\x01'
        esc, err = take_buf(ffi, lib, lib.py_json_escape_str(raw, len(raw)))
        assert err == 0
        assert esc == b'a\\"b\\\\c\\n\\t\\u0001'

        rt, err = take_buf(ffi, lib, lib.py_json_unescape_str(esc, len(esc)))
        assert err == 0
        assert rt == raw

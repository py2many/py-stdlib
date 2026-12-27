"""Differential tests for stdlib.tomllib against CPython tomllib."""

import io
import math
import tomllib as py_toml

import pytest

from stdlib import tomllib as s_toml

SAMPLE_TOML = """
# Top-level comment
title = "TOML Example"
enabled = true
disabled = false
dec = 1_000_000
neg = -42
hex = 0xDEAD_BEEF
oct = 0o755
bin = 0b1010_0101
flt = 3.14159
sci = 1e6
sci2 = -2.5E-3
pos_inf = inf
neg_inf = -inf
lit = 'C:\\Users\\alice\\name'
ml_basic = \"\"\"
hello\\
   world\\n"quoted"\"\"\"
ml_lit = '''
line1
line2 'single'
'''
escape_str = "a\\tb\\nc\\"d\\\\e\\u0041\\U0001F600"

odt = 1979-05-27T07:32:00Z
odt_off = 1979-05-27T00:32:00-07:00
ldt = 1979-05-27 07:32:00.999999
ld = 1979-05-27
lt = 07:32:00.5

[owner]
name = "Alice"
"quoted.key" = 123
'lit key' = "val"
nested.a.b = [1, 2, 3,]

[database]
ports = [
    8000,
    8001, # inline comment
    8002,
]
point = { x = 1, y = 2 }

[[products]]
name = "Hammer"
sku = 738594937

[[products]]
name = "Nail"
sku = 284758393

[[products.tags]]
label = "steel"

[server.tls]
cert = "/etc/cert.pem"
"""


def _assert_toml_eq(got, exp):
    if isinstance(exp, float) and math.isnan(exp):
        assert isinstance(got, float) and math.isnan(got)
    elif isinstance(exp, dict):
        assert isinstance(got, dict)
        assert got.keys() == exp.keys()
        for k in exp:
            _assert_toml_eq(got[k], exp[k])
    elif isinstance(exp, list):
        assert isinstance(got, list)
        assert len(got) == len(exp)
        for a, b in zip(got, exp):
            _assert_toml_eq(a, b)
    else:
        assert type(got) is type(exp)
        assert got == exp


def test_loads_comprehensive_differential():
    got = s_toml.loads(SAMPLE_TOML)
    exp = py_toml.loads(SAMPLE_TOML)
    _assert_toml_eq(got, exp)


def test_nan_differential():
    doc = "a = nan\nb = +nan\nc = -nan\n"
    got = s_toml.loads(doc)
    for k in ("a", "b", "c"):
        assert math.isnan(got[k])


def test_load_binary_fp():
    data = SAMPLE_TOML.encode("utf-8")
    got = s_toml.load(io.BytesIO(data))
    exp = py_toml.load(io.BytesIO(data))
    _assert_toml_eq(got, exp)


def test_load_rejects_text_stream():
    with pytest.raises(TypeError):
        s_toml.load(io.StringIO("a = 1"))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "bad",
    [
        "a = 1\na = 2\n",
        "[t]\na = 1\n[t]\nb = 2\n",
        "a = { x = 1, }\n",
        "a = 01\n",
        "a = 1__2\n",
        "a = 'unterminated\n",
        'a = "bad\\q"\n',
        "bad key = 1\n",
        "[a]\nb = 1\n[a]\n",
    ],
)
def test_decode_errors(bad):
    with pytest.raises(s_toml.TOMLDecodeError):
        s_toml.loads(bad)

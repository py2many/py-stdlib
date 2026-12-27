import uuid as py_uuid

import pytest

from stdlib import uuid as my_uuid


def test_namespaces_match_cpython():
    for name in [
        "NAMESPACE_DNS",
        "NAMESPACE_URL",
        "NAMESPACE_OID",
        "NAMESPACE_X500",
    ]:
        assert str(getattr(my_uuid, name)) == str(getattr(py_uuid, name))
        assert getattr(my_uuid, name).bytes == getattr(py_uuid, name).bytes


def test_uuid_constructors_and_properties():
    hx = "12345678-1234-5678-1234-567812345678"
    ref = py_uuid.UUID(hx)
    u = my_uuid.UUID(hx)
    assert str(u) == str(ref)
    assert repr(u) == repr(ref)
    assert u.hex == ref.hex
    assert u.bytes == ref.bytes
    assert u.bytes_le == ref.bytes_le
    assert u.int == ref.int
    assert u.fields == ref.fields
    assert u.variant == ref.variant
    assert u.version == ref.version

    assert my_uuid.UUID(bytes=ref.bytes) == u
    assert my_uuid.UUID(bytes_le=ref.bytes_le) == u
    assert my_uuid.UUID(fields=ref.fields) == u
    assert my_uuid.UUID(int=ref.int) == u
    assert my_uuid.UUID(f"urn:uuid:{{{hx.upper()}}}") == u
    assert hash(u) == hash(my_uuid.UUID(bytes=ref.bytes))


def test_uuid_version_setting():
    raw = bytes(range(16))
    u4 = my_uuid.UUID(bytes=raw, version=4)
    ref4 = py_uuid.UUID(bytes=raw, version=4)
    assert str(u4) == str(ref4)
    assert u4.version == 4
    assert u4.variant == my_uuid.RFC_4122


def test_uuid_ordering_and_equality():
    a = my_uuid.UUID(int=1)
    b = my_uuid.UUID(int=2)
    assert a < b
    assert a <= b
    assert b > a
    assert b >= a
    assert a != b
    assert (a == "not a uuid") is False


def test_uuid4():
    seen = set()
    for _ in range(10):
        u = my_uuid.uuid4()
        assert u.version == 4
        assert u.variant == my_uuid.RFC_4122
        assert len(str(u)) == 36
        # Verify round-trip through CPython uuid.UUID
        parsed = py_uuid.UUID(str(u))
        assert parsed.version == 4
        assert parsed.variant == py_uuid.RFC_4122
        seen.add(u)
    assert len(seen) == 10


@pytest.mark.parametrize(
    "ns_name,val",
    [
        ("NAMESPACE_DNS", "python.org"),
        ("NAMESPACE_DNS", "example.com"),
        ("NAMESPACE_URL", "https://example.org/resource"),
        ("NAMESPACE_OID", "1.2.3.4"),
        ("NAMESPACE_X500", "CN=test,O=org"),
        ("NAMESPACE_DNS", "üñîçødé.example"),
        ("NAMESPACE_DNS", b"raw-bytes-name"),
    ],
)
def test_uuid5_matches_cpython(ns_name, val):
    my_ns = getattr(my_uuid, ns_name)
    py_ns = getattr(py_uuid, ns_name)
    actual = my_uuid.uuid5(my_ns, val)
    expected = py_uuid.uuid5(py_ns, val)
    assert str(actual) == str(expected)
    assert actual.bytes == expected.bytes
    assert actual.version == 5
    assert actual.variant == my_uuid.RFC_4122


def test_uuid_validation_errors():
    with pytest.raises(TypeError):
        my_uuid.UUID()
    with pytest.raises(TypeError):
        my_uuid.UUID(hex="0" * 32, int=0)
    with pytest.raises(ValueError):
        my_uuid.UUID("not-a-uuid")
    with pytest.raises(ValueError):
        my_uuid.UUID(bytes=b"short")
    with pytest.raises(ValueError):
        my_uuid.UUID(int=-1)
    with pytest.raises(ValueError):
        my_uuid.UUID(int=1 << 128)
    with pytest.raises(ValueError):
        my_uuid.UUID(bytes=b"\x00" * 16, version=6)
